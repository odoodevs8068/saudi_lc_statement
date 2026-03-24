/** @odoo-module **/
import { Component } from "@odoo/owl";
import { standardFieldProps } from "@web/views/fields/standard_field_props";

export class FieldWidgetJsonBase extends Component {
    static props = {
        ...standardFieldProps,
    };

    get items() {
        const raw = this.props.record.data[this.props.name];
        if (!raw) {
            return [];
        }
        try {
            return JSON.parse(raw);
        } catch (e) {
            console.error("Invalid JSON ", raw);
            return [];
        }
    }
}
