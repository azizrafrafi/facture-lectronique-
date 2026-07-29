# -*- coding: utf-8 -*-

import base64
import xml.etree.ElementTree as ET
from xml.dom import minidom

from odoo import models, fields, api
from odoo.exceptions import UserError


class WithholdingCertificate(models.Model):
    _name = "withholding.certificate"
    _description = "Certificat de retenue à la source TEJ"

    name = fields.Char(
        string="Référence certificat",
        required=True,
        default="CERT-RS-001"
    )

    invoice_id = fields.Many2one(
        comodel_name="account.move",
        string="Facture",
        domain="[('move_type', '=', 'out_invoice')]",
        help="Facture liée à ce certificat de retenue à la source.",
    )
    invoice_number = fields.Char(string="Numéro facture")
    payment_date = fields.Date(string="Date paiement", required=True, default=fields.Date.today)
    invoice_year = fields.Char(string="Année facturation", default=lambda self: str(fields.Date.today().year))

    declarant_name = fields.Char(string="Raison sociale déclarant")
    declarant_address = fields.Char(string="Adresse d?clarant")
    declarant_matricule = fields.Char(string="Matricule fiscal déclarant", required=True)
    declarant_category = fields.Selection([
        ("PM", "Personne Morale"),
        ("PP", "Personne Physique"),
    ], string="Catégorie déclarant", default="PM", required=True)

    beneficiary_type = fields.Selection([
        ("matricule", "Entreprise"),
        ("cin", "Personne physique"),
    ], string="Type bénéficiaire", default="matricule", required=True)

    beneficiary_name = fields.Char(string="Nom / Raison sociale bénéficiaire", required=True)
    beneficiary_address = fields.Char(string="Adresse bénéficiaire", required=True)
    beneficiary_matricule = fields.Char(string="Matricule fiscal bénéficiaire")
    beneficiary_cin = fields.Char(string="CIN bénéficiaire")
    beneficiary_birthdate = fields.Char(string="Date naissance bénéficiaire")
    beneficiary_category = fields.Selection([
        ("PM", "Personne Morale"),
        ("PP", "Personne Physique"),
    ], string="Catégorie bénéficiaire", default="PM", required=True)

    beneficiary_email = fields.Char(string="Email bénéficiaire", default="client@test.com")
    beneficiary_phone = fields.Char(string="Téléphone bénéficiaire", default="99999999")
    beneficiary_resident = fields.Selection([
        ("1", "Résident"),
        ("0", "Non résident"),
    ], string="Résident", default="1", required=True)

    amount_ht = fields.Float(string="Montant HT", required=True)
    tva_rate = fields.Float(string="Taux TVA", default=19.0)
    rs_rate = fields.Float(string="Taux retenue à la source", default=1.5)
    rs_rate_option = fields.Selection([
        ("0.5", "Retenue 0.5%"),
        ("1.0", "Retenue 1%"),
        ("1.5", "Retenue 1.5%"),
        ("2.5", "Retenue 2.5%"),
        ("3.0", "Retenue 3%"),
        ("5.0", "Retenue 5%"),
        ("10.0", "Retenue 10%"),
        ("15.0", "Retenue 15%"),
        ("20.0", "Retenue 20%"),
    ], string="Taux de la retenue", default="1.5")

    amount_tva = fields.Float(string="Montant TVA", compute="_compute_amounts", store=True)
    amount_ttc = fields.Float(string="Montant TTC", compute="_compute_amounts", store=True)
    amount_rs = fields.Float(string="Montant retenue", compute="_compute_amounts", store=True)
    amount_net = fields.Float(string="Montant net servi", compute="_compute_amounts", store=True)

    xml_file = fields.Binary(string="Fichier XML TEJ", readonly=True)
    xml_filename = fields.Char(string="Nom fichier XML", readonly=True)

    @api.depends("amount_ht", "tva_rate", "rs_rate")
    def _compute_amounts(self):
        for rec in self:
            rec.amount_tva = rec.amount_ht * rec.tva_rate / 100
            rec.amount_ttc = rec.amount_ht + rec.amount_tva
            rec.amount_rs = rec.amount_ttc * rec.rs_rate / 100
            rec.amount_net = rec.amount_ttc - rec.amount_rs

    @api.onchange("rs_rate_option")
    def _onchange_rs_rate_option(self):
        for rec in self:
            if rec.rs_rate_option:
                rec.rs_rate = float(rec.rs_rate_option)

    @api.onchange("invoice_id")
    def _onchange_invoice_id(self):
        for rec in self:
            if not rec.invoice_id:
                continue
            invoice = rec.invoice_id
            partner = invoice.partner_id

            rec.invoice_number = invoice.name
            rec.payment_date = invoice.invoice_date or rec.payment_date
            rec.invoice_year = str(invoice.invoice_date.year) if invoice.invoice_date else rec.invoice_year
            rec.amount_ht = invoice.amount_untaxed
            if invoice.amount_untaxed:
                rec.tva_rate = round((invoice.amount_tax / invoice.amount_untaxed) * 100, 2)

            if invoice.company_id:
                company_partner = invoice.company_id.partner_id
                rec.declarant_name = company_partner.name or rec.declarant_name
                rec.declarant_address = getattr(company_partner, 'contact_address', None) or company_partner.street or rec.declarant_address
                rec.declarant_matricule = company_partner.vat or rec.declarant_matricule
                rec.declarant_category = 'PM'

            if partner:
                rec.beneficiary_name = partner.name or rec.beneficiary_name
                rec.beneficiary_address = getattr(partner, 'contact_address', None) or partner.street or rec.beneficiary_address
                if partner.vat:
                    rec.beneficiary_type = 'matricule'
                    rec.beneficiary_matricule = partner.vat
                else:
                    rec.beneficiary_type = 'cin'
                    rec.beneficiary_cin = getattr(partner, 'identification_id', None) or getattr(partner, 'company_registry', None) or rec.beneficiary_cin
                rec.beneficiary_email = partner.email or rec.beneficiary_email
                rec.beneficiary_phone = getattr(partner, 'phone', None) or getattr(partner, 'mobile', None) or getattr(partner, 'phone2', None) or rec.beneficiary_phone
                rec.beneficiary_category = 'PM' if partner.is_company else 'PP'

    def _to_millimes(self, amount):
        return str(round((amount or 0.0) * 1000))

    def _format_rate(self, rate):
        return "{:.2f}".format(rate or 0.0)

    def _date_to_tej(self, date_value):
        if not date_value:
            raise UserError("La date de paiement est obligatoire.")
        return date_value.strftime("%d/%m/%Y")

    def _validate_data(self):
        for rec in self:
            if not rec.declarant_matricule:
                raise UserError("Le matricule fiscal du déclarant est obligatoire.")

            if len(rec.declarant_matricule or "") != 8:
                raise UserError("Le matricule fiscal déclarant doit contenir 7 chiffres + 1 lettre. Exemple : 1234567X")

            if rec.beneficiary_type == "matricule":
                if not rec.beneficiary_matricule:
                    raise UserError("Le matricule fiscal du bénéficiaire est obligatoire.")
                if len(rec.beneficiary_matricule or "") != 8:
                    raise UserError("Le matricule bénéficiaire doit contenir 7 chiffres + 1 lettre. Exemple : 7654321Y")

            if rec.beneficiary_type == "cin":
                if not rec.beneficiary_cin:
                    raise UserError("Le CIN du bénéficiaire est obligatoire.")
                if len(rec.beneficiary_cin or "") != 8:
                    raise UserError("Le CIN doit contenir 8 chiffres.")
                if not rec.beneficiary_birthdate:
                    raise UserError("La date de naissance est obligatoire pour un bénéficiaire avec CIN. Format : dd/mm/yyyy")

    def action_generate_xml(self):
        for rec in self:
            rec._validate_data()

            declarant_matricule = rec.declarant_matricule
            if not declarant_matricule:
                raise UserError("Le matricule fiscal du déclarant est obligatoire.")

            payment_date = rec.payment_date
            if not payment_date:
                raise UserError("La date de paiement est obligatoire.")

            root = ET.Element("DeclarationsRS", {"VersionSchema": "1.0"})

            # Declarant
            declarant = ET.SubElement(root, "Declarant")
            ET.SubElement(declarant, "TypeIdentifiant").text = "1"
            ET.SubElement(declarant, "Identifiant").text = declarant_matricule.upper()
            ET.SubElement(declarant, "CategorieContribuable").text = rec.declarant_category or ""

            # ReferenceDeclaration
            reference = ET.SubElement(root, "ReferenceDeclaration")
            ET.SubElement(reference, "ActeDepot").text = "0"
            ET.SubElement(reference, "AnneeDepot").text = str(payment_date.year)
            ET.SubElement(reference, "MoisDepot").text = str(payment_date.month).zfill(2)

            # AjouterCertificats
            ajouter_certificats = ET.SubElement(root, "AjouterCertificats")
            certificat = ET.SubElement(ajouter_certificats, "Certificat")

            # Beneficiaire
            beneficiaire = ET.SubElement(certificat, "Beneficiaire")
            id_taxpayer = ET.SubElement(beneficiaire, "IdTaxpayer")

            if rec.beneficiary_type == "matricule":
                beneficiary_matricule = rec.beneficiary_matricule or ""
                mf = ET.SubElement(id_taxpayer, "MatriculeFiscal")
                ET.SubElement(mf, "TypeIdentifiant").text = "1"
                ET.SubElement(mf, "Identifiant").text = beneficiary_matricule.upper()
                ET.SubElement(mf, "CategorieContribuable").text = rec.beneficiary_category or ""

            elif rec.beneficiary_type == "cin":
                cin = ET.SubElement(id_taxpayer, "CIN")
                ET.SubElement(cin, "TypeIdentifiant").text = "2"
                ET.SubElement(cin, "Identifiant").text = rec.beneficiary_cin or ""
                ET.SubElement(cin, "DateNaissance").text = rec.beneficiary_birthdate or ""
                ET.SubElement(cin, "CategorieContribuable").text = "PP"

            ET.SubElement(beneficiaire, "Resident").text = rec.beneficiary_resident or ""
            ET.SubElement(beneficiaire, "NometprenonOuRaisonsociale").text = rec.beneficiary_name or ""
            ET.SubElement(beneficiaire, "Adresse").text = rec.beneficiary_address or ""

            infos_contact = ET.SubElement(beneficiaire, "InfosContact")
            ET.SubElement(infos_contact, "AdresseMail").text = rec.beneficiary_email or "client@test.com"
            ET.SubElement(infos_contact, "NumTel").text = rec.beneficiary_phone or "99999999"

            # Date paiement + référence
            ET.SubElement(certificat, "DatePayement").text = rec._date_to_tej(payment_date)
            ET.SubElement(certificat, "Ref_certif_chez_declarant").text = rec.name or ""

            # ListeOperations
            liste_operations = ET.SubElement(certificat, "ListeOperations")
            operation = ET.SubElement(liste_operations, "Operation", {"IdTypeOperation": "RS001"})

            ET.SubElement(operation, "AnneeFacturation").text = rec.invoice_year or ""
            ET.SubElement(operation, "CNPC").text = "0"
            ET.SubElement(operation, "P_Charge").text = "0"
            ET.SubElement(operation, "MontantHT").text = rec._to_millimes(rec.amount_ht)
            ET.SubElement(operation, "TauxRS").text = rec._format_rate(rec.rs_rate)
            ET.SubElement(operation, "TauxTVA").text = rec._format_rate(rec.tva_rate)
            ET.SubElement(operation, "MontantTVA").text = rec._to_millimes(rec.amount_tva)
            ET.SubElement(operation, "MontantTTC").text = rec._to_millimes(rec.amount_ttc)
            ET.SubElement(operation, "MontantRS").text = rec._to_millimes(rec.amount_rs)
            ET.SubElement(operation, "MontantNetServi").text = rec._to_millimes(rec.amount_net)

            # TotalPayement
            total = ET.SubElement(certificat, "TotalPayement")
            ET.SubElement(total, "TotalMontantHT").text = rec._to_millimes(rec.amount_ht)
            ET.SubElement(total, "TotalMontantTVA").text = rec._to_millimes(rec.amount_tva)
            ET.SubElement(total, "TotalMontantTTC").text = rec._to_millimes(rec.amount_ttc)
            ET.SubElement(total, "TotalMontantRS").text = rec._to_millimes(rec.amount_rs)
            ET.SubElement(total, "TotalTaxes").text = "0"
            ET.SubElement(total, "TotalMontantNetServi").text = rec._to_millimes(rec.amount_net)

            rough_xml = ET.tostring(root, encoding="utf-8")
            pretty_xml = minidom.parseString(rough_xml).toprettyxml(indent="    ", encoding="UTF-8")

            filename = f"{declarant_matricule.upper()}-{payment_date.year}-{str(payment_date.month).zfill(2)}-0.xml"

            rec.xml_file = base64.b64encode(pretty_xml)
            rec.xml_filename = filename

        return {
            "type": "ir.actions.act_window",
            "res_model": "withholding.certificate",
            "view_mode": "form",
            "res_id": self.id,
            "target": "current",
        }

    def action_download_xml(self):
        self.ensure_one()
        if not self.xml_file:
            self.action_generate_xml()

        return {
            "type": "ir.actions.act_url",
            "url": f"/web/content/withholding.certificate/{self.id}/xml_file/{self.xml_filename}?download=true",
            "target": "self",
        }
    def action_preview_certificate(self):
        self.ensure_one()
        return self.env.ref("electronic_invoice_tn.action_report_withholding_certificate").report_action(self)

