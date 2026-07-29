/** @odoo-module **/

import { registry } from "@web/core/registry";
import { Component } from "@odoo/owl";

class AccountingBilanDashboard extends Component {
    static template = "electronic_invoice_tn.AccountingBilanDashboard";

    setup() {
        // Simple component setup for Power BI embed dashboard
    }
}

const actionRegistry = registry.category("actions");
try {
    actionRegistry.add(
        "electronic_invoice_tn.accounting_bilan_dashboard",
        AccountingBilanDashboard
    );
} catch (_error) {}
// Backward-compatible alias to avoid tag/key mismatches.
try {
    actionRegistry.add("accounting_bilan_dashboard", AccountingBilanDashboard);
} catch (_error) {}
