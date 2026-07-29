from collections import defaultdict
import calendar
from datetime import date, timedelta

from odoo import api, fields, models


class AccountingBilanDashboard(models.AbstractModel):
    _name = "accounting.bilan.dashboard"
    _description = "Enterprise Accounting Bilan Dashboard"

    def _get_company_profile(self, company):
        partner = company.partner_id
        partner_phone = getattr(partner, "phone", False) or getattr(partner, "mobile", False) or ""
        return {
            "id": company.id,
            "name": company.name,
            "email": company.email or partner.email or "",
            "phone": company.phone or partner_phone,
            "website": company.website or "",
            "vat": company.vat or "",
            "currency_symbol": company.currency_id.symbol or "TND",
            "street": partner.street or "",
            "street2": partner.street2 or "",
            "city": partner.city or "",
            "zip": partner.zip or "",
            "country": partner.country_id.name or "",
            "logo_url": f"/web/image?model=res.company&id={company.id}&field=logo",
        }

    @api.model
    def get_bilan_dashboard_data(self):
        company = self.env.company
        company_profile = self._get_company_profile(company)
        today = fields.Date.context_today(self)

        date_from = self.env.context.get("dashboard_date_from")
        date_to = self.env.context.get("dashboard_date_to")

        if date_from and date_to:
            current_start = fields.Date.from_string(date_from)
            current_end = fields.Date.from_string(date_to)
        else:
            current_year = today.year
            current_start = date(current_year, 1, 1)
            current_end = date(current_year, 12, 31)

        if current_start > current_end:
            current_start, current_end = current_end, current_start

        # Inclusive period length for a fair N vs N-1 comparison.
        period_days = (current_end - current_start).days + 1
        previous_end = current_start - timedelta(days=1)
        previous_start = previous_end - timedelta(days=period_days - 1)

        Move = self.env["account.move"]
        MoveLine = self.env["account.move.line"]

        def _round(amount):
            return round(amount or 0.0, 2)

        def _safe_divide(numerator, denominator, as_percent=False):
            if denominator is None or abs(denominator) < 0.01:
                return None
            value = numerator / denominator
            if as_percent:
                value *= 100
            return _round(value)

        def _safe_lower(value):
            return (value or "").strip().lower()

        def _code(account):
            return (account.code or "").strip()

        def _posted_lines(date_from=None, date_to=None):
            domain = [
                ("company_id", "=", company.id),
                ("move_id.state", "=", "posted"),
                ("account_id", "!=", False),
            ]
            if date_from:
                domain.append(("date", ">=", date_from))
            if date_to:
                domain.append(("date", "<=", date_to))
            return MoveLine.search(domain)

        def _group_lines(lines):
            grouped = {}
            for line in lines:
                account = line.account_id
                if not account:
                    continue

                if account.id not in grouped:
                    grouped[account.id] = {
                        "account": account,
                        "code": account.code or "",
                        "name": account.name or "",
                        "account_type": getattr(account, "account_type", ""),
                        "balance": 0.0,
                    }

                grouped[account.id]["balance"] += line.balance or 0.0

            return grouped

        def _debit_amount(balance):
            return _round(balance)

        def _credit_amount(balance):
            return _round(-balance)

        def _rows_from_grouped(grouped_dict, nature="debit"):
            rows = []
            for data in grouped_dict.values():
                balance = data["balance"]
                amount = _debit_amount(balance) if nature == "debit" else _credit_amount(balance)
                if abs(amount) < 0.01:
                    continue
                rows.append({
                    "code": data["code"],
                    "name": data["name"],
                    "amount": amount,
                })

            rows.sort(key=lambda x: (x["code"], x["name"]))
            return rows

        def _sum_rows(rows):
            return _round(sum(row["amount"] for row in rows))

        def _classify_balance_sheet(grouped):
            actif_immobilise = {}
            actif_circulant = {}
            capitaux_propres = {}
            provisions = {}
            dettes_long_terme = {}
            dettes_court_terme = {}

            for acc_id, data in grouped.items():
                account = data["account"]
                code = _code(account)
                acc_type = data.get("account_type", "")
                balance = data["balance"]

                if code.startswith(("6", "7")) or acc_type.startswith("income") or acc_type.startswith("expense"):
                    continue

                cat = "actif_circulant"

                if code.startswith("1") or acc_type == "equity":
                    if code.startswith("15"):
                        cat = "provisions"
                    elif code.startswith(("16", "17", "18")) or acc_type == "liability_non_current":
                        cat = "dettes_long_terme"
                    else:
                        cat = "capitaux_propres"

                elif code.startswith("2") or acc_type in ("asset_non_current", "asset_fixed"):
                    cat = "actif_immobilise"

                elif code.startswith("3") or acc_type == "asset_inventory":
                    cat = "actif_circulant"

                elif code.startswith("4") or acc_type in ("asset_receivable", "liability_payable"):
                    if code.startswith(("40", "44", "45", "46", "47", "48")) or acc_type in (
                        "liability_payable",
                        "liability_current",
                    ):
                        cat = "dettes_court_terme"
                    else:
                        cat = "actif_circulant"

                elif code.startswith("5") or acc_type == "asset_cash":
                    cat = "dettes_court_terme" if balance < -0.01 else "actif_circulant"

                if cat == "actif_immobilise":
                    actif_immobilise[acc_id] = data
                elif cat == "actif_circulant":
                    actif_circulant[acc_id] = data
                elif cat == "capitaux_propres":
                    capitaux_propres[acc_id] = data
                elif cat == "provisions":
                    provisions[acc_id] = data
                elif cat == "dettes_long_terme":
                    dettes_long_terme[acc_id] = data
                elif cat == "dettes_court_terme":
                    dettes_court_terme[acc_id] = data

            return {
                "actif_immobilise": actif_immobilise,
                "actif_circulant": actif_circulant,
                "capitaux_propres": capitaux_propres,
                "provisions": provisions,
                "dettes_long_terme": dettes_long_terme,
                "dettes_court_terme": dettes_court_terme,
            }

        def _compute_pnl(grouped):
            produits = {}
            charges = {}

            for acc_id, data in grouped.items():
                account = data["account"]
                code = _code(account)
                acc_type = data.get("account_type", "")

                if code.startswith("7") or acc_type in ("income", "income_other"):
                    produits[acc_id] = data
                elif code.startswith("6") or acc_type in ("expense", "expense_depreciation", "expense_direct_cost"):
                    charges[acc_id] = data

            produits_list = _rows_from_grouped(produits, nature="credit")
            charges_list = _rows_from_grouped(charges, nature="debit")

            total_produits = _sum_rows(produits_list)
            total_charges = _sum_rows(charges_list)
            resultat_net = _round(total_produits - total_charges)

            return {
                "produits": produits_list[:8],
                "charges": charges_list[:8],
                "total_produits": total_produits,
                "total_charges": total_charges,
                "resultat_net": resultat_net,
            }

        def _compute_tva_collectee(lines):
            tax_sale_lines = lines.filtered(
                lambda l: l.tax_line_id and getattr(l.tax_line_id, "type_tax_use", False) == "sale"
            )
            amount = _round(sum(-line.balance for line in tax_sale_lines if line.balance < 0))
            if amount:
                return amount

            fallback = lines.filtered(
                lambda l: l.account_id and (
                    "tva" in _safe_lower(l.account_id.name)
                    or "vat" in _safe_lower(l.account_id.name)
                    or "taxe" in _safe_lower(l.account_id.name)
                )
            )
            return _round(sum(-line.balance for line in fallback if line.balance < 0))

        def _compute_period(balance_end_date, pnl_start_date, pnl_end_date, label):
            balance_lines = _posted_lines(date_to=balance_end_date)
            pnl_lines = _posted_lines(date_from=pnl_start_date, date_to=pnl_end_date)

            grouped_balance = _group_lines(balance_lines)
            grouped_pnl = _group_lines(pnl_lines)
            bs = _classify_balance_sheet(grouped_balance)

            actif_immobilise = _rows_from_grouped(bs["actif_immobilise"], nature="debit")
            actif_circulant = _rows_from_grouped(bs["actif_circulant"], nature="debit")
            capitaux_propres = _rows_from_grouped(bs["capitaux_propres"], nature="credit")
            provisions = _rows_from_grouped(bs["provisions"], nature="credit")
            dettes_long_terme = _rows_from_grouped(bs["dettes_long_terme"], nature="credit")
            dettes_court_terme = _rows_from_grouped(bs["dettes_court_terme"], nature="credit")

            total_actif_immobilise = _sum_rows(actif_immobilise)
            total_actif_circulant = _sum_rows(actif_circulant)
            total_actif = _round(total_actif_immobilise + total_actif_circulant)

            total_capitaux_propres = _sum_rows(capitaux_propres)
            total_provisions = _sum_rows(provisions)
            total_dettes_long_terme = _sum_rows(dettes_long_terme)
            total_dettes_court_terme = _sum_rows(dettes_court_terme)

            pnl = _compute_pnl(grouped_pnl)
            resultat_net = pnl["resultat_net"]

            if abs(resultat_net) >= 0.01:
                capitaux_propres.append({
                    "code": "RESULT",
                    "name": f"Resultat de l'exercice {label}" if resultat_net > 0 else f"Perte de l'exercice {label}",
                    "amount": resultat_net,
                })
                total_capitaux_propres = _round(total_capitaux_propres + resultat_net)

            total_passif = _round(
                total_capitaux_propres
                + total_provisions
                + total_dettes_long_terme
                + total_dettes_court_terme
            )

            receivable_lines = balance_lines.filtered(
                lambda l: l.account_id and _code(l.account_id).startswith(("41", "42", "43"))
            )
            cash_lines = balance_lines.filtered(
                lambda l: l.account_id and _code(l.account_id).startswith("5")
            )
            payable_lines = balance_lines.filtered(
                lambda l: l.account_id and _code(l.account_id).startswith(("40", "44", "45", "46", "47", "48"))
            )
            stock_lines = balance_lines.filtered(
                lambda l: l.account_id and _code(l.account_id).startswith("3")
            )

            creances_clients = _round(sum(line.balance for line in receivable_lines if line.balance > 0))
            disponibilites = _round(sum(line.balance for line in cash_lines if line.balance > 0))
            total_dettes = _round(total_provisions + total_dettes_long_terme + total_dettes_court_terme)
            dettes_exploitation = _round(sum(-line.balance for line in payable_lines if line.balance < 0))
            stocks = _round(sum(line.balance for line in stock_lines if line.balance > 0))
            tva_collectee = _compute_tva_collectee(balance_lines)

            liquidite_generale = _safe_divide(total_actif_circulant, total_dettes_court_terme)
            liquidite_reduite = _safe_divide(total_actif_circulant - stocks, total_dettes_court_terme)
            taux_endettement = _safe_divide(total_dettes, total_capitaux_propres, as_percent=True) if total_capitaux_propres > 0 else None
            autonomie_financiere = _safe_divide(total_capitaux_propres, total_passif, as_percent=True) if total_passif > 0 else None
            couverture_immobilisations = _safe_divide(total_capitaux_propres + total_dettes_long_terme, total_actif_immobilise, as_percent=True) if total_actif_immobilise > 0 else None
            rentabilite_nette = _safe_divide(resultat_net, pnl["total_produits"], as_percent=True)
            fonds_roulement = _round(total_capitaux_propres + total_dettes_long_terme - total_actif_immobilise)
            bfr = _round(creances_clients + stocks - dettes_exploitation)
            tresorerie_nette = _round(fonds_roulement - bfr)
            ecart_bilan = _round(total_actif - total_passif)

            return {
                "label": label,
                "total_actif": total_actif,
                "total_passif": total_passif,
                "ecart_bilan": ecart_bilan,
                "resultat_net": resultat_net,
                "total_produits": pnl["total_produits"],
                "total_charges": pnl["total_charges"],
                "tva_collectee": tva_collectee,
                "creances_clients": creances_clients,
                "disponibilites": disponibilites,
                "total_dettes": total_dettes,
                "stocks": stocks,
                "dettes_exploitation": dettes_exploitation,
                "liquidite_generale": liquidite_generale,
                "liquidite_reduite": liquidite_reduite,
                "taux_endettement": taux_endettement,
                "autonomie_financiere": autonomie_financiere,
                "couverture_immobilisations": couverture_immobilisations,
                "rentabilite_nette": rentabilite_nette,
                "fonds_roulement": fonds_roulement,
                "bfr": bfr,
                "tresorerie_nette": tresorerie_nette,
                "actif_immobilise": actif_immobilise[:6],
                "actif_circulant": actif_circulant[:6],
                "capitaux_propres": capitaux_propres[:6],
                "provisions": provisions[:6],
                "dettes_long_terme": dettes_long_terme[:6],
                "dettes_court_terme": dettes_court_terme[:6],
                "total_actif_immobilise": total_actif_immobilise,
                "total_actif_circulant": total_actif_circulant,
                "total_capitaux_propres": total_capitaux_propres,
                "total_provisions": total_provisions,
                "total_dettes_long_terme": total_dettes_long_terme,
                "total_dettes_court_terme": total_dettes_court_terme,
                "produits": pnl["produits"],
                "charges": pnl["charges"],
            }

        current = _compute_period(current_end, current_start, current_end, "N")
        previous = _compute_period(previous_end, previous_start, previous_end, "N-1")

        move_fields = Move._fields

        einvoice_domain = [
            ("company_id", "=", company.id),
            ("move_type", "=", "out_invoice"),
            ("state", "=", "posted"),
            ("invoice_date", ">=", current_start),
            ("invoice_date", "<=", current_end),
        ]

        if "is_electronic_invoice" in move_fields:
            einvoice_domain.append(("is_electronic_invoice", "=", True))

        e_invoices = Move.search(einvoice_domain, order="invoice_date asc, id asc")
        total_einvoice_amount = _round(sum(e_invoices.mapped("amount_total"))) if e_invoices else 0.0

        accepted_einvoices = self.env["account.move"]
        rejected_einvoices = self.env["account.move"]

        if "electronic_state" in move_fields:
            accepted_values = ["accepted", "done", "validated", "approved", "success"]
            rejected_values = ["rejected", "refused", "error", "failed"]

            accepted_einvoices = e_invoices.filtered(
                lambda m: (m.electronic_state or "").lower() in accepted_values
            )
            rejected_einvoices = e_invoices.filtered(
                lambda m: (m.electronic_state or "").lower() in rejected_values
            )

        accepted_einvoice_amount = _round(sum(accepted_einvoices.mapped("amount_total"))) if accepted_einvoices else 0.0
        rejected_einvoice_amount = _round(sum(rejected_einvoices.mapped("amount_total"))) if rejected_einvoices else 0.0

        einvoice_share_in_revenue = _round(
            (total_einvoice_amount / current["total_produits"]) * 100
        ) if current["total_produits"] else 0.0

        invoices = Move.search([
            ("company_id", "=", company.id),
            ("move_type", "=", "out_invoice"),
            ("state", "=", "posted"),
            ("invoice_date", ">=", current_start),
            ("invoice_date", "<=", current_end),
        ], order="invoice_date asc, id asc")

        monthly_data = defaultdict(lambda: {"revenue": 0.0, "paid": 0.0})
        for inv in invoices:
            if not inv.invoice_date:
                continue
            month_number = inv.invoice_date.month
            monthly_data[month_number]["revenue"] += inv.amount_total or 0.0
            monthly_data[month_number]["paid"] += (inv.amount_total - inv.amount_residual) or 0.0

        monthly_chart = []
        for month in range(1, 13):
            values = monthly_data.get(month, {"revenue": 0.0, "paid": 0.0})
            monthly_chart.append({
                "month": calendar.month_abbr[month],
                "revenue": _round(values["revenue"]),
                "paid": _round(values["paid"]),
            })

        customer_invoices = Move.search([
            ("company_id", "=", company.id),
            ("move_type", "=", "out_invoice"),
            ("state", "=", "posted"),
            ("invoice_date", ">=", current_start),
            ("invoice_date", "<=", current_end),
        ])

        customer_totals = defaultdict(float)
        today_date = fields.Date.context_today(self)

        for inv in customer_invoices:
            partner_name = inv.partner_id.name or "Client inconnu"
            customer_totals[partner_name] += inv.amount_total or 0.0

        all_overdue_invoices = Move.search([
            ("company_id", "=", company.id),
            ("move_type", "=", "out_invoice"),
            ("state", "=", "posted"),
            ("payment_state", "not in", ["paid", "in_payment", "reversed"]),
            ("invoice_date_due", "<", today_date),
        ])

        overdue_customers = defaultdict(float)
        for inv in all_overdue_invoices:
            partner_name = inv.partner_id.name or "Client inconnu"
            overdue_customers[partner_name] += inv.amount_residual or 0.0

        top_customers = sorted(
            [{"name": name, "amount": _round(amount)} for name, amount in customer_totals.items()],
            key=lambda x: x["amount"],
            reverse=True,
        )[:5]

        overdue_customers_list = sorted(
            [{"name": name, "amount": _round(amount)} for name, amount in overdue_customers.items()],
            key=lambda x: x["amount"],
            reverse=True,
        )[:5]

        vendor_bills = Move.search([
            ("company_id", "=", company.id),
            ("move_type", "in", ["in_invoice", "in_refund"]),
            ("state", "=", "posted"),
            ("invoice_date", ">=", current_start),
            ("invoice_date", "<=", current_end),
        ])

        vendor_totals = defaultdict(float)
        for bill in vendor_bills:
            partner_name = bill.partner_id.name or "Fournisseur inconnu"
            vendor_totals[partner_name] += bill.amount_total or 0.0

        top_vendors = sorted(
            [{"name": name, "amount": _round(amount)} for name, amount in vendor_totals.items()],
            key=lambda x: x["amount"],
            reverse=True,
        )[:5]

        def _compute_pct(c_val, p_val):
            if p_val is None or abs(p_val) < 0.01:
                return None
            return _round(((c_val - p_val) / abs(p_val)) * 100)

        delta_revenue = _round(current["total_produits"] - previous["total_produits"])
        delta_revenue_pct = _compute_pct(current["total_produits"], previous["total_produits"])

        delta_result = _round(current["resultat_net"] - previous["resultat_net"])
        delta_result_pct = _compute_pct(current["resultat_net"], previous["resultat_net"])

        delta_cash = _round(current["disponibilites"] - previous["disponibilites"])
        delta_cash_pct = _compute_pct(current["disponibilites"], previous["disponibilites"])

        def _compute_top_balance_variations(current_grouped, previous_grouped, limit=5):
            variations = []
            account_ids = set(current_grouped.keys()) | set(previous_grouped.keys())
            for acc_id in account_ids:
                current_data = current_grouped.get(acc_id)
                previous_data = previous_grouped.get(acc_id)

                account = (current_data or previous_data or {}).get("account")
                if not account:
                    continue

                code = _code(account)
                acc_type = (current_data or previous_data or {}).get("account_type", "")
                if code.startswith(("6", "7")) or acc_type.startswith("income") or acc_type.startswith("expense"):
                    continue

                current_balance = _round((current_data or {}).get("balance", 0.0))
                previous_balance = _round((previous_data or {}).get("balance", 0.0))
                delta = _round(current_balance - previous_balance)
                if abs(delta) < 0.01:
                    continue

                variations.append({
                    "code": code,
                    "name": account.name or "",
                    "current_balance": current_balance,
                    "previous_balance": previous_balance,
                    "delta": delta,
                    "delta_abs": abs(delta),
                })

            variations.sort(key=lambda x: x["delta_abs"], reverse=True)
            return variations[:limit]

        current_grouped_balance = _group_lines(_posted_lines(date_to=current_end))
        previous_grouped_balance = _group_lines(_posted_lines(date_to=previous_end))
        top_balance_variations = _compute_top_balance_variations(current_grouped_balance, previous_grouped_balance)

        overdue_total = _round(sum(item["amount"] for item in overdue_customers_list))
        overdue_ratio = _round((overdue_total / current["creances_clients"]) * 100) if current["creances_clients"] else 0.0

        alerts = []
        if abs(current["ecart_bilan"]) > 1:
            alerts.append({
                "level": "danger",
                "title": "Desequilibre du bilan",
                "message": f"Actif et passif non equilibres (ecart {current['ecart_bilan']}).",
            })
        if current["liquidite_generale"] is not None and current["liquidite_generale"] < 0.8:
            alerts.append({
                "level": "danger",
                "title": "Liquidite critique",
                "message": f"Liquidite generale faible ({current['liquidite_generale']}).",
            })
        elif current["liquidite_generale"] is not None and current["liquidite_generale"] < 1.0:
            alerts.append({
                "level": "warning",
                "title": "Liquidite sous surveillance",
                "message": f"Liquidite generale inferieure a 1 ({current['liquidite_generale']}).",
            })
        if current["resultat_net"] < 0:
            alerts.append({
                "level": "warning",
                "title": "Resultat negatif",
                "message": f"Perte sur la periode: {current['resultat_net']}",
            })
        if overdue_ratio > 35:
            alerts.append({
                "level": "warning",
                "title": "Risque de recouvrement",
                "message": f"Impayes eleves ({overdue_ratio}% des creances clients).",
            })
        if not alerts:
            alerts.append({
                "level": "success",
                "title": "Situation saine",
                "message": "Aucune alerte critique detectee sur la periode.",
            })

        return {
            "company_id": company.id,
            "company_name": company.name,
            "company": company_profile,
            "currency_symbol": company_profile["currency_symbol"],
            "date_from": current_start.strftime("%Y-%m-%d"),
            "date_to": current_end.strftime("%Y-%m-%d"),
            "current": current,
            "previous": previous,
            "delta_revenue": delta_revenue,
            "delta_revenue_pct": delta_revenue_pct,
            "delta_result": delta_result,
            "delta_result_pct": delta_result_pct,
            "delta_cash": delta_cash,
            "delta_cash_pct": delta_cash_pct,
            "total_einvoice_amount": total_einvoice_amount,
            "accepted_einvoice_amount": accepted_einvoice_amount,
            "rejected_einvoice_amount": rejected_einvoice_amount,
            "accepted_einvoice_count": len(accepted_einvoices),
            "rejected_einvoice_count": len(rejected_einvoices),
            "einvoice_share_in_revenue": einvoice_share_in_revenue,
            "monthly_chart": monthly_chart,
            "top_customers": top_customers,
            "overdue_customers": overdue_customers_list,
            "top_vendors": top_vendors,
            "overdue_ratio": overdue_ratio,
            "top_balance_variations": top_balance_variations,
            "alert": alerts[0],
            "alerts": alerts,
        }