/** @odoo-module **/

import { registry } from "@web/core/registry";
import { Component, useState, onWillStart } from "@odoo/owl";
import { useService } from "@web/core/utils/hooks";

class EInvoiceHistory extends Component {
    setup() {
        this.orm = useService("orm");
        this.actionService = useService("action");

        this.state = useState({
            loading: true,
            invoices: [],
            filter: "all",
            search: "",
        });

        this.openInvoice = this.openInvoice.bind(this);
        this.setFilter = this.setFilter.bind(this);
        this.onSearch = this.onSearch.bind(this);
        this.filteredInvoices = this.filteredInvoices.bind(this);

        onWillStart(async () => {
            await this.loadHistory();
        });
    }

    async loadHistory() {
        try {
            this.state.invoices = await this.orm.call(
                "electronic.invoice.history",
                "get_history_data",
                []
            );
        } catch (error) {
            console.error("History loading error:", error);
        } finally {
            this.state.loading = false;
        }
    }

    setFilter(filter) {
        this.state.filter = filter;
    }

    onSearch(ev) {
        this.state.search = (ev.target.value || "").toLowerCase();
    }

    filteredInvoices() {
        let data = this.state.invoices || [];

        if (this.state.filter !== "all") {
            data = data.filter((i) => i.state === this.state.filter);
        }

        if (this.state.search) {
            data = data.filter((i) =>
                (i.name && i.name.toLowerCase().includes(this.state.search)) ||
                (i.customer && i.customer.toLowerCase().includes(this.state.search)) ||
                (i.ttn_reference && i.ttn_reference.toLowerCase().includes(this.state.search))
            );
        }

        return data;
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

    openInvoice(invoiceId) {
        this.actionService.doAction({
            type: "ir.actions.client",
            tag: "einvoice_detail_action",
            params: {
                invoice_id: invoiceId,
            },
            context: {
                invoice_id: invoiceId,
            },
        });
    }
}

EInvoiceHistory.template = "electronic_invoice_tn.EInvoiceHistoryTemplate";

registry.category("actions").add("einvoice_history_action", EInvoiceHistory);