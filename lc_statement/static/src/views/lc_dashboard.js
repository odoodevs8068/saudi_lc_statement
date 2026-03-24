/** @odoo-module */
import { useService } from "@web/core/utils/hooks";
import { Component, onWillStart, useState} from "@odoo/owl";

export class LCDashBoard extends Component {
    static template = "lc_statement.LCDashBoard";
    static props = {};

    setup() {
        this.orm = useService("orm");
        this.action = useService("action");
        this.state = useState({
            collapsed: false,
        });

        onWillStart(async () => {
            this.LcData = await this.orm.call("lc_statement", "retrieve_dashboard_status_data");
            console.log("FilteredData", this.LcData)
        });
    }

    toggleDashboard() {
        this.state.collapsed = !this.state.collapsed;
    }

    async setSearchContext(ev) {
        const filter_name = ev.currentTarget.getAttribute("filter_name");
        const filters = filter_name.split(",");
        const searchItems = this.env.searchModel.getSearchItems((item) =>
            filters.includes(item.name)
        );
        const FilteredData = await this.orm.call("lc_statement", "lc_total_amount_summary", [searchItems]);

        console.log("FilteredData", FilteredData)
        this.LcData.total_lc_amt = FilteredData.total_lc_amt || 0;
        this.LcData.total_foreign_amt = FilteredData?.total_foreign_amt  || 0;
        this.LcData.total_billed_amt = FilteredData?.total_billed_amt  || 0;
        this.LcData.total_paid_amt = FilteredData?.total_paid_amt  || 0;
        this.LcData.outstanding_amt = FilteredData?.outstanding_amt  || 0;

        this.env.searchModel.query = [];
        for (const item of searchItems) {
            this.env.searchModel.toggleSearchItem(item.id);
        }
    }
}
