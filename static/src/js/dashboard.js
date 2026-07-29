/** @odoo-module **/

import { registry } from "@web/core/registry";
import { Component } from "@odoo/owl";

class BidDashboard extends Component {
    setup() {
        // Simple OWL component hosting the Power BI sales dashboard
    }
}

BidDashboard.template = "BidDashboardTemplate";
registry.category("actions").add("bid_dashboard", BidDashboard);
