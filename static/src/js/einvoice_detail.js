/** @odoo-module **/

import { registry } from "@web/core/registry";
import { Component, useState, onWillStart, onMounted } from "@odoo/owl";
import { useService } from "@web/core/utils/hooks";

class EInvoiceDetail extends Component {
    setup() {
        this.orm = useService("orm");
        this.actionService = useService("action");

        this.state = useState({
            loading: true,
            invoice: {},
            actionMessage: "",
            actionMessageType: "success",
        });

        onWillStart(async () => {
            await this.loadInvoiceDetail();
        });

        onMounted(() => {
            const detailScroll = document.querySelector(".ei-detail-page-scroll");
            if (detailScroll) {
                detailScroll.scrollTop = 0;
            }
        });
    }

    async loadInvoiceDetail() {
        try {
            const action = this.props.action || {};

            const invoiceId =
                action.params?.invoice_id ||
                action.context?.invoice_id ||
                action.context?.params?.invoice_id;

            if (!invoiceId) {
                this.state.invoice = {};
                return;
            }

            const result = await this.orm.call(
                "electronic.invoice.detail",
                "get_invoice_detail",
                [invoiceId]
            );

            this.state.invoice = result || {};

            if (!this.state.invoice.history) {
                this.state.invoice.history = this.buildInitialHistory();
            }
        } catch (error) {
            console.error("Detail loading error:", error);
        } finally {
            this.state.loading = false;
        }
    }

    buildInitialHistory() {
        const state = this.state.invoice.state || "draft";
        const date = this.state.invoice.date || "2026-03-18";

        const history = [
            { datetime: `${date} 09:00`, action: "Facture créée dans Odoo", type: "info" },
        ];

        const order = ["draft", "xml_generated", "signed", "sent", "accepted"];
        const rejectedOrder = ["draft", "xml_generated", "signed", "sent", "rejected"];
        const errorOrder = ["draft", "xml_generated", "signed", "sent", "error"];

        let currentOrder = order;
        if (state === "rejected") {
            currentOrder = rejectedOrder;
        } else if (state === "error") {
            currentOrder = errorOrder;
        }

        const currentIndex = currentOrder.indexOf(state);

        if (currentIndex >= 1) {
            history.push({
                datetime: `${date} 09:15`,
                action: "XML généré",
                type: "success",
            });
        }

        if (currentIndex >= 2) {
            history.push({
                datetime: `${date} 09:25`,
                action: "Facture signée",
                type: "success",
            });
        }

        if (currentIndex >= 3) {
            history.push({
                datetime: `${date} 09:35`,
                action: "Facture envoyée à TTN",
                type: "success",
            });
        }

        if (state === "accepted") {
            history.push({
                datetime: `${date} 09:45`,
                action: "Réponse TTN : facture acceptée",
                type: "success",
            });
        }

        if (state === "rejected") {
            history.push({
                datetime: `${date} 09:45`,
                action: "Réponse TTN : facture rejetée",
                type: "warning",
            });
        }

        if (state === "error") {
            history.push({
                datetime: `${date} 09:45`,
                action: "Erreur critique détectée lors du traitement TTN",
                type: "danger",
            });
        }

        return history.reverse();
    }

    addHistory(action, type = "info") {
        if (!this.state.invoice.history) {
            this.state.invoice.history = [];
        }

        const now = new Date();
        const yyyy = now.getFullYear();
        const mm = String(now.getMonth() + 1).padStart(2, "0");
        const dd = String(now.getDate()).padStart(2, "0");
        const hh = String(now.getHours()).padStart(2, "0");
        const mi = String(now.getMinutes()).padStart(2, "0");

        this.state.invoice.history.unshift({
            datetime: `${yyyy}-${mm}-${dd} ${hh}:${mi}`,
            action,
            type,
        });
    }

    getStateLabel(state) {
        const labels = {
            draft: "Brouillon",
            xml_generated: "XML généré",
            signed: "Signée",
            sent: "Envoyée TTN",
            accepted: "Acceptée",
            rejected: "Rejetée",
            error: "Erreur",
        };
        return labels[state] || state || "-";
    }

    getStateBadgeClass(state) {
        const classes = {
            draft: "ei-badge-draft",
            xml_generated: "ei-badge-xml",
            signed: "ei-badge-signed",
            sent: "ei-badge-sent",
            accepted: "ei-badge-accepted",
            rejected: "ei-badge-rejected",
            error: "ei-badge-error",
        };
        return classes[state] || "ei-badge-draft";
    }

    getEnvironmentLabel(env) {
        const labels = {
            sandbox: "Sandbox",
            production: "Production",
        };
        return labels[env] || env || "-";
    }

    hasCriticalError() {
        return this.state.invoice.state === "error" || !!this.state.invoice.last_error;
    }

    getTimelineSteps() {
        const state = this.state.invoice.state || "draft";

        const baseSteps = [
            { key: "draft", label: "Brouillon" },
            { key: "xml_generated", label: "XML généré" },
            { key: "signed", label: "Signée" },
            { key: "sent", label: "Envoyée TTN" },
        ];

        let steps = [...baseSteps];

        if (state === "accepted") {
            steps.push({ key: "accepted", label: "Acceptée" });
        } else if (state === "rejected") {
            steps.push({ key: "rejected", label: "Rejetée" });
        } else if (state === "error") {
            steps.push({ key: "error", label: "Erreur" });
        } else {
            steps.push({ key: "accepted", label: "Acceptée" });
        }

        return steps.map((step) => ({
            ...step,
            status: this.getStepStatus(step.key, state),
        }));
    }

    getStepStatus(stepKey, currentState) {
        const normalOrder = ["draft", "xml_generated", "signed", "sent", "accepted"];
        const rejectedOrder = ["draft", "xml_generated", "signed", "sent", "rejected"];
        const errorOrder = ["draft", "xml_generated", "signed", "sent", "error"];

        let order = normalOrder;
        if (currentState === "rejected") {
            order = rejectedOrder;
        } else if (currentState === "error") {
            order = errorOrder;
        }

        const currentIndex = order.indexOf(currentState);
        const stepIndex = order.indexOf(stepKey);

        if (stepIndex === -1) {
            return "pending";
        }
        if (stepIndex < currentIndex) {
            return "done";
        }
        if (stepIndex === currentIndex) {
            return "current";
        }
        return "pending";
    }

    getHistoryBadgeClass(type) {
        const classes = {
            success: "ei-history-success",
            info: "ei-history-info",
            warning: "ei-history-warning",
            danger: "ei-history-danger",
        };
        return classes[type] || "ei-history-info";
    }

    showMessage(message, type = "success") {
        this.state.actionMessage = message;
        this.state.actionMessageType = type;

        setTimeout(() => {
            this.state.actionMessage = "";
        }, 2500);
    }

    relaunchSend() {
        const currentState = this.state.invoice.state || "draft";

        if (currentState === "accepted") {
            this.showMessage("Cette facture est déjà acceptée. Aucun renvoi nécessaire.", "warning");
            this.addHistory("Tentative de relance ignorée : facture déjà acceptée", "warning");
        } else if (currentState === "sent") {
            this.showMessage("Cette facture a déjà été envoyée. Vérifiez le statut TTN avant une nouvelle relance.", "info");
            this.addHistory("Relance demandée mais facture déjà envoyée", "info");
        } else if (currentState === "rejected" || currentState === "error") {
            this.state.invoice.state = "sent";
            this.state.invoice.response_message = "Envoi relancé en mode simulation.";
            this.state.invoice.last_error = "";
            this.showMessage("Relance simulée avec succès après rejet ou erreur.", "success");
            this.addHistory("Relance d'envoi effectuée après rejet ou erreur", "success");
        } else if (currentState === "signed" || currentState === "xml_generated" || currentState === "draft") {
            this.state.invoice.state = "sent";
            this.state.invoice.response_message = "Envoi relancé en mode simulation.";
            this.state.invoice.last_error = "";
            this.showMessage("Envoi relancé avec succès en mode simulation.", "success");
            this.addHistory("Envoi relancé en mode simulation", "success");
        } else {
            this.showMessage("Action non disponible pour ce statut.", "warning");
            this.addHistory("Action de relance non disponible", "warning");
        }
    }

    checkTTNStatus() {
        const currentState = this.state.invoice.state || "draft";

        if (currentState === "accepted") {
            this.showMessage("Le statut TTN est déjà final : facture acceptée.", "info");
            this.addHistory("Consultation TTN : facture déjà acceptée", "info");
            return;
        }

        if (currentState === "rejected") {
            this.showMessage("Le statut TTN est déjà final : facture rejetée.", "warning");
            this.addHistory("Consultation TTN : facture déjà rejetée", "warning");
            return;
        }

        if (currentState !== "sent") {
            this.showMessage("La consultation TTN est disponible après envoi de la facture.", "warning");
            this.addHistory("Consultation TTN impossible : facture non envoyée", "warning");
            return;
        }

        this.addHistory("Consultation du statut TTN", "info");

        const randomValue = Math.random();

        if (randomValue < 0.6) {
            this.state.invoice.state = "accepted";
            this.state.invoice.response_message = "Réponse TTN simulée : facture acceptée.";
            this.state.invoice.last_error = "";
            this.showMessage("Statut TTN mis à jour : facture acceptée.", "success");
            this.addHistory("Réponse TTN : facture acceptée", "success");
        } else if (randomValue < 0.9) {
            this.state.invoice.state = "rejected";
            this.state.invoice.last_error = "Réponse TTN simulée : rejet pour contrôle métier.";
            this.state.invoice.response_message = "Réponse TTN simulée : facture rejetée.";
            this.showMessage("Statut TTN mis à jour : facture rejetée.", "warning");
            this.addHistory("Réponse TTN : facture rejetée", "warning");
        } else {
            this.state.invoice.state = "error";
            this.state.invoice.last_error = "Erreur TTN simulée : service indisponible ou réponse invalide.";
            this.state.invoice.response_message = "Échec de récupération du statut TTN.";
            this.showMessage("Erreur TTN simulée détectée.", "warning");
            this.addHistory("Erreur critique TTN : service indisponible", "danger");
        }
    }

    goBack() {
        window.history.back();
    }

    openOdooInvoice() {
        if (!this.state.invoice.id) {
            return;
        }

        this.actionService.doAction({
            type: "ir.actions.act_window",
            res_model: "account.move",
            res_id: this.state.invoice.id,
            views: [[false, "form"]],
            target: "current",
        });
    }
}

EInvoiceDetail.template = "electronic_invoice_tn.EInvoiceDetailTemplate";

registry.category("actions").add("einvoice_detail_action", EInvoiceDetail);