/** @odoo-module **/

import { registry } from "@web/core/registry";
import { listView } from "@web/views/list/list_view";
import { ListRenderer } from "@web/views/list/list_renderer";
import { LCDashBoard } from "./lc_dashboard";

export class LCDashBoardRenderer extends ListRenderer {
    static template = "lc_statement.LCListView";
    static components = Object.assign({}, ListRenderer.components, { LCDashBoard });
}

export const LCDashBoardListView = {
    ...listView,
    Renderer: LCDashBoardRenderer,
};

registry.category("views").add("lc_dashboard_list", LCDashBoardListView);
