/** @odoo-module **/
import { patch } from "@web/core/utils/patch";
import { useService } from "@web/core/utils/hooks";
import { _t } from "@web/core/l10n/translation";
import { AlertDialog } from "@web/core/confirmation_dialog/confirmation_dialog";
import { ControlButtons } from "@point_of_sale/app/screens/product_screen/control_buttons/control_buttons";
import { SelectPartnerButton } from "@point_of_sale/app/screens/product_screen/control_buttons/select_partner_button/select_partner_button";
import { WebcamDialog } from "../components/webcam_dialog";


patch(SelectPartnerButton.prototype, {
    async setup() {
        super.setup();
        this.dialogService = useService('dialog');
    },

    onClickOpenCamera(ev){
        ev.stopPropagation()
        this.dialogService.add(WebcamDialog, {});
    },

    async onClickGetWeight(){
        try {
            const pos_id = this.pos.config.id;
            const response = await fetch(`/iot/get_weight?pos_id=${pos_id}`, {
                method: 'GET',
                headers: {
                    'Content-Type': 'application/json',
                },
            });
            
            const result = await response.json();
            
            if (result.status === 'Success' && result.data) {
                const weight = result.data.weight || 0;
                
                // Get current order and last orderline
                const order = this.pos.get_order();
                if (order) {
                    const orderlines = order.get_orderlines();
                    if (orderlines.length > 0) {
                        const lastOrderline = orderlines[orderlines.length - 1];
                        
                        // Update quantity with the weight
                        if (weight > 0) {
                            lastOrderline.set_quantity(weight);
                        }
                    }
                }
            } else {
                console.error('Error getting weight:', result.message);
            }
        } catch (error) {
            console.error('Error fetching weight:', error);
            
            this.dialog.add(AlertDialog, {
                title: _t("Error"),
                body: _t(error),
            });
        }
    },
});

patch(ControlButtons.prototype, {
    async setup() {
        super.setup();
        this.dialogService = useService('dialog');
    },

    onClickOpenCamera(ev){
        ev.stopPropagation()
        this.dialogService.add(WebcamDialog, {});
    },

    async onClickGetWeight(){
        try {
            const posId = this.pos.config.id;
            const response = await fetch(`/iot/get_weight?pos_id=${posId}`, {
                method: 'GET',
                headers: {
                    'Content-Type': 'application/json',
                },
            });
            
            const result = await response.json();
            
            if (result.status === 'Success' && result.data) {
                const weight = result.data.weight || 0;
                
                // Get current order and last orderline
                const order = this.pos.get_order();
                if (order) {
                    const orderlines = order.get_orderlines();
                    if (orderlines.length > 0) {
                        const lastOrderline = orderlines[orderlines.length - 1];
                        
                        // Update quantity with the weight
                        if (weight > 0) {
                            lastOrderline.set_quantity(weight);
                        }
                    }
                }
            } else {
                console.error('Error getting weight:', result.message);
            }
        } catch (error) {
            console.error('Error fetching weight:', error);
            
            this.dialog.add(AlertDialog, {
                title: _t("Error"),
                body: _t(error),
            });
        }
    },
});
