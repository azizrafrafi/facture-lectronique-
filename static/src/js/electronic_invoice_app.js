/** @odoo-module **/

import { registry } from "@web/core/registry";
import { Component, useState, onWillStart } from "@odoo/owl";
import { useService } from "@web/core/utils/hooks";

class ElectronicInvoiceApp extends Component {
    setup() {
        this.orm = useService("orm");

        this.state = useState({
            demoMode: true,

            // Navigation
            page: "home",
            currentStep: 1,
            completedSteps: [],
            activeMode: "digigo",

            // Sous-étapes
            digigoStep: 1,
            cachetStep: 1,
            usbStep: 1,

            // TTN
            ttnStatus: null, // null | not_submitted | submitted
            ttnConfig: {
                environment: "sandbox",
                clientId: "",
                clientSecret: "",
                tested: false,
                status: "not_started",
                lastMessage: "",
            },

            // El Fatoora
            fatooraConfig: {
                environment: "sandbox",
                apiKey: "",
                secretKey: "",
                tested: false,
                status: "not_started",
                lastMessage: "",
            },

            // Système
            systemStatus: {
                signature: "in_progress",
                ttnConnection: "not_started",
                certificate: "not_started",
            },

            // Test facture
            invoiceTest: {
                sent: false,
                status: "not_started",
                reference: "",
                hash: "",
                lastMessage: "",
            },

            // Formulaires DigiGo
            digigoForm: {
                nom: "",
                prenom: "",
                cin: "",
                telephone: "",
                email: "",
                otp: "",
                identityDoc: "",
                selfieDoc: "",
            },

            // Formulaires Cachet
            cachetForm: {
                companyName: "",
                fiscalId: "",
                tradeRegister: "",
                address: "",
                email: "",
                phone: "",
                certificateFile: "",
                certificatePassword: "",
            },

            // Formulaire USB
            usbForm: {
                holder: "",
                keyType: "id-trust",
                serialNumber: "",
                workstation: "",
            },

            // UX
            showEmailTestModal: false,
            showEmailProdModal: false,
            notification: null,
            history: [],

            // KPI
            loading: true,
            dashboard: {
                invoice_total: 0,
                invoice_sent: 0,
                invoice_accepted: 0,
                invoice_rejected: 0,
            },
        });

        onWillStart(async () => {
            await this.loadDashboardData();
            this.pushHistory("Application ouverte");
        });
    }

    async loadDashboardData() {
        try {
            const data = await this.orm.call(
                "electronic.invoice.dashboard",
                "get_dashboard_data",
                []
            );

            this.state.dashboard = data || {
                invoice_total: 0,
                invoice_sent: 0,
                invoice_accepted: 0,
                invoice_rejected: 0,
            };
        } catch (error) {
            console.error("Erreur lors du chargement des KPI :", error);
        } finally {
            this.state.loading = false;
        }
    }

    // =========================
    // Getters KPI
    // =========================
    getInvoiceTotal() {
        return this.state.dashboard.invoice_total || 0;
    }

    getInvoiceSent() {
        return this.state.dashboard.invoice_sent || 0;
    }

    getInvoiceAccepted() {
        return this.state.dashboard.invoice_accepted || 0;
    }

    getInvoiceRejected() {
        return this.state.dashboard.invoice_rejected || 0;
    }

    // =========================
    // Helpers
    // =========================
    pushHistory(message) {
        const now = new Date().toLocaleString();
        this.state.history.unshift({
            date: now,
            message,
        });
    }

    notify(type, message) {
        this.state.notification = { type, message };
    }

    clearNotification() {
        this.state.notification = null;
    }

    markStepCompleted(step) {
        if (!this.state.completedSteps.includes(step)) {
            this.state.completedSteps.push(step);
        }
    }

    goToPage(page) {
        this.state.page = page;
        this.clearNotification();
    }

    // =========================
    // Navigation principale
    // =========================
    goToSteps = () => {
        this.state.page = "steps";
        this.state.currentStep = 1;
        this.pushHistory("Démarrage du parcours d’activation");
    };

    goToHome = () => {
        this.goToPage("home");
    };

    goToStep1 = () => {
        this.state.page = "steps";
        this.state.currentStep = 1;
    };

    goToStep2 = () => {
        this.state.page = "steps";
        this.state.currentStep = 2;
    };

    goToStep3 = () => {
        this.state.page = "steps";
        this.state.currentStep = 3;
    };

    openSummary = () => {
        this.goToPage("summary");
    };

    openHistory = () => {
        this.goToPage("history");
    };

    // =========================
    // Step completion
    // =========================
    completeStep1 = () => {
        this.markStepCompleted(1);
        this.state.currentStep = 2;
        this.pushHistory("Étape 1 terminée : signature électronique");
    };

    completeStep2 = () => {
        this.markStepCompleted(2);
        this.state.currentStep = 3;
        this.pushHistory("Étape 2 terminée : préparation TTN");
    };

    completeStep3 = () => {
        this.markStepCompleted(3);
        this.pushHistory("Étape 3 terminée : activation finale");
    };

    // =========================
    // TTN status
    // =========================
    setTtnNotSubmitted = () => {
        this.state.ttnStatus = "not_submitted";
        this.pushHistory("TTN non encore soumise");
    };

    setTtnSubmitted = () => {
        this.state.ttnStatus = "submitted";
        this.pushHistory("TTN déjà soumise");
    };

    // =========================
    // Signature mode
    // =========================
    setDigigo = () => {
        this.state.activeMode = "digigo";
    };

    setCachet = () => {
        this.state.activeMode = "cachet";
    };

    setUsb = () => {
        this.state.activeMode = "usb";
    };

    handleSignature = () => {
        if (this.state.activeMode === "digigo") {
            this.openDigigo();
        } else if (this.state.activeMode === "cachet") {
            this.openCachet();
        } else {
            this.openUsb();
        }
    };

    // =========================
    // DigiGo
    // =========================
    openDigigo = () => {
        this.state.page = "digigo";
        this.state.digigoStep = 1;
        this.pushHistory("Parcours DigiGo lancé");
    };

    nextDigigo = () => {
        if (this.state.digigoStep < 4) {
            this.state.digigoStep++;
        }
    };

    prevDigigo = () => {
        if (this.state.digigoStep > 1) {
            this.state.digigoStep--;
        }
    };

    finishDigigo = () => {
        this.markStepCompleted(1);
        this.state.systemStatus.signature = "done";
        this.state.systemStatus.certificate = "done";
        this.state.page = "steps";
        this.state.currentStep = 2;
        this.notify("success", "Parcours DigiGo terminé en mode simulation.");
        this.pushHistory("Signature DigiGo simulée avec succès");
    };

    // =========================
    // Cachet
    // =========================
    openCachet = () => {
        this.state.page = "cachet";
        this.state.cachetStep = 1;
        this.pushHistory("Parcours Cachet lancé");
    };

    nextCachet = () => {
        if (this.state.cachetStep < 6) {
            this.state.cachetStep++;
        }
    };

    prevCachet = () => {
        if (this.state.cachetStep > 1) {
            this.state.cachetStep--;
        }
    };

    finishCachet = () => {
        this.markStepCompleted(1);
        this.state.systemStatus.signature = "done";
        this.state.systemStatus.certificate = "done";
        this.state.page = "steps";
        this.state.currentStep = 2;
        this.notify("success", "Cachet électronique terminé en mode simulation.");
        this.pushHistory("Cachet entreprise simulé avec succès");
    };

    // =========================
    // USB
    // =========================
    openUsb = () => {
        this.state.page = "usb";
        this.state.usbStep = 1;
        this.pushHistory("Parcours certificat USB lancé");
    };

    nextUsb = () => {
        if (this.state.usbStep < 3) {
            this.state.usbStep++;
        }
    };

    prevUsb = () => {
        if (this.state.usbStep > 1) {
            this.state.usbStep--;
        }
    };

    finishUsb = () => {
        this.markStepCompleted(1);
        this.state.systemStatus.signature = "done";
        this.state.systemStatus.certificate = "done";
        this.state.page = "steps";
        this.state.currentStep = 2;
        this.notify("success", "Certificat USB validé en mode simulation.");
        this.pushHistory("Certificat USB simulé avec succès");
    };

    // =========================
    // Config TTN
    // =========================
    openTTNConfig = () => {
        this.goToPage("ttn_config");
    };

    testTTNConnection = () => {
        this.state.ttnConfig.tested = true;
        this.state.ttnConfig.status = "done";
        this.state.ttnConfig.lastMessage = "Connexion TTN simulée : OK";
        this.state.systemStatus.ttnConnection = "done";
        this.notify("success", "Connexion TTN simulée avec succès.");
        this.pushHistory("Test connexion TTN simulé");
    };

    saveTTNConfig = () => {
        this.state.ttnConfig.status = "in_progress";
        this.notify("success", "Configuration TTN enregistrée localement.");
        this.pushHistory("Configuration TTN enregistrée");
    };

    // =========================
    // Config El Fatoora
    // =========================
    openFatooraConfig = () => {
        this.goToPage("fatoora_config");
    };

    testFatooraConnection = () => {
        this.state.fatooraConfig.tested = true;
        this.state.fatooraConfig.status = "done";
        this.state.fatooraConfig.lastMessage = "Connexion El Fatoora simulée : OK";
        this.notify("success", "Connexion El Fatoora simulée avec succès.");
        this.pushHistory("Test connexion El Fatoora simulé");
    };

    saveFatooraConfig = () => {
        this.state.fatooraConfig.status = "in_progress";
        this.notify("success", "Configuration El Fatoora enregistrée localement.");
        this.pushHistory("Configuration El Fatoora enregistrée");
    };

    // =========================
    // Système
    // =========================
    openSystemStatus = () => {
        this.goToPage("system_status");
    };

    getStatusLabel(status) {
        const map = {
            not_started: "Non commencé",
            in_progress: "En cours",
            done: "Terminé",
            waiting_external: "En attente externe",
            error: "Erreur",
        };
        return map[status] || "Inconnu";
    }

    // =========================
    // Test facture
    // =========================
    openInvoiceTest = () => {
        this.goToPage("invoice_test");
    };

    simulateInvoiceTest = () => {
        this.state.invoiceTest.sent = true;
        this.state.invoiceTest.status = "done";
        this.state.invoiceTest.reference = "TTN-DEMO-0001";
        this.state.invoiceTest.hash = "HASH-DEMO-ABC123";
        this.state.invoiceTest.lastMessage = "Facture test simulée : acceptée";
        this.notify("success", "Facture test envoyée en mode simulation.");
        this.pushHistory("Facture test simulée envoyée");
        this.completeStep3();
    };

    // =========================
    // Téléchargements
    // =========================
    downloadTtnFiles = () => {
        const link = document.createElement("a");
        link.href = "/electronic_invoice_tn/static/src/files/dossier_adhesion_TTN.zip";
        link.download = "dossier_adhesion_TTN.zip";
        document.body.appendChild(link);
        link.click();
        document.body.removeChild(link);
        this.pushHistory("Dossier TTN téléchargé");
    };

    // =========================
    // Email modal
    // =========================
    openEmailTestModal = () => {
        this.state.showEmailTestModal = true;
    };

    closeEmailTestModal = () => {
        this.state.showEmailTestModal = false;
    };

    openEmailProdModal = () => {
        this.state.showEmailProdModal = true;
    };

    closeEmailProdModal = () => {
        this.state.showEmailProdModal = false;
    };

    copyText(text) {
        navigator.clipboard.writeText(text);
        this.notify("success", "Texte copié dans le presse-papiers.");
    }

    getEmailTestBody() {
        return `Bonjour,

Demande d'accès à l'environnement de test – Plateforme elfatoura.

En ma qualité de représentant légal de l'entreprise [Nom de l’entreprise], je vous transmets les informations nécessaires pour l’activation de l’environnement de test.

Entreprise : [Nom entreprise]
Matricule fiscal : [Numéro fiscal]
Adresse email : [email entreprise]

Cordialement.`;
    }

    getEmailProdBody() {
        return `Bonjour,

Demande d'accès à l'environnement de production – Plateforme elfatoura.

En ma qualité de représentant légal de l'entreprise [Nom de l’entreprise], je vous transmets les informations nécessaires pour l’activation de l’environnement de production.

Entreprise : [Nom entreprise]
Matricule fiscal : [Numéro fiscal]
Adresse email : [email entreprise]

Cordialement.`;
    }
}

ElectronicInvoiceApp.template = "ElectronicInvoiceAppTemplate";

registry.category("actions").add("electronic_invoice_app", ElectronicInvoiceApp);