/** @odoo-module **/

import { registry } from "@web/core/registry";
import { FieldWidgetJsonBase } from "../components/field_widget_component";

export class LCTotalAmountCardComponent extends FieldWidgetJsonBase {}
LCTotalAmountCardComponent.template = "lc_statement.LCTotalAmountCardWidget";
export const LCTotalAmountCardWidget = {
    component: LCTotalAmountCardComponent,
    supportedTypes: ["json", "char"],
};

registry.category("fields").add(
    "lc_total_card_json",
    LCTotalAmountCardWidget
);

export class LCTotalAmountBadgeComponent extends FieldWidgetJsonBase {}
LCTotalAmountBadgeComponent.template = "lc_statement.LCTotalAmountBadgeWidget";
export const LCTotalAmountBadgeWidget = {
    component: LCTotalAmountBadgeComponent,
    supportedTypes: ["json", "char"],
};

registry.category("fields").add(
    "lc_total_badge_json",
    LCTotalAmountBadgeWidget
);

