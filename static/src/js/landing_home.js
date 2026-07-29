/** @odoo-module **/

import { registry } from "@web/core/registry";
import { Component, useState } from "@odoo/owl";
import { useService } from "@web/core/utils/hooks";

class LandingHome extends Component {
    static template = "electronic_invoice_tn.LandingHomeTemplate";

    setup() {
        this.actionService = useService("action");
        this.userName = "Utilisateur";
        this.state = useState({
            activeFaq: null,
        });
    }

    toggleFaq(index) {
        if (this.state.activeFaq === index) {
            this.state.activeFaq = null;
        } else {
            this.state.activeFaq = index;
        }
    }

    openGeneralDashboard() {
        this.actionService.doAction("electronic_invoice_tn.action_bid_dashboard");
    }

    openEInvoiceDashboard() {
        this.actionService.doAction("electronic_invoice_tn.action_einvoice_dashboard");
    }

    openAccountingDashboard() {
        this.actionService.doAction("electronic_invoice_tn.action_accounting_bilan_dashboard_v2");
    }

    openPurchaseDashboard() {
        this.actionService.doAction("electronic_invoice_tn.action_purchase_dashboard");
    }

    openWizard() {
        this.actionService.doAction("electronic_invoice_tn.action_electronic_invoice_app");
    }

    openInvoices() {
        this.actionService.doAction("account.action_move_out_invoice_type");
    }

    openEInvoiceHistory() {
        this.actionService.doAction("electronic_invoice_tn.action_einvoice_history");
    }
}

const actionRegistry = registry.category("actions");
try {
    actionRegistry.add("landing_home_action", LandingHome);
} catch (_error) {}
// Alias for compatibility across existing action tags/cached menus.
try {
    actionRegistry.add("electronic_invoice_tn.landing_home_action", LandingHome);
} catch (_error) {}
