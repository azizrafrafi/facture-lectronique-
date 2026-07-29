/** @odoo-module **/

import { registry } from "@web/core/registry";
import { Component, useState, onWillStart } from "@odoo/owl";
import { useService } from "@web/core/utils/hooks";

class EInvoiceDashboard extends Component {
    setup() {
        // Simple OWL component hosting the Power BI iframe dashboard
    }
}

EInvoiceDashboard.template = "electronic_invoice_tn.EInvoiceDashboardTemplate";
registry.category("actions").add("einvoice_dashboard_action", EInvoiceDashboard);
