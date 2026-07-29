/** @odoo-module **/

import { registry } from "@web/core/registry";
import { Component } from "@odoo/owl";

class PurchaseDashboard extends Component {
    setup() {
        // Simple OWL component hosting the Power BI purchase dashboard
    }
}

PurchaseDashboard.template = "electronic_invoice_tn.PurchaseDashboardTemplate";
registry.category("actions").add("purchase_dashboard_action", PurchaseDashboard);
