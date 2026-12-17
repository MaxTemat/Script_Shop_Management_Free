import { Component, onWillStart, onWillUnmount, useEffect, useRef, useState } from "@odoo/owl";
import { loadBundle } from "@web/core/assets";
import { registry } from "@web/core/registry";
import { _t } from "@web/core/l10n/translation";
import { useService } from "@web/core/utils/hooks";
import { formatMonetary } from "@web/views/fields/formatters";
import { standardActionServiceProps } from "@web/webclient/actions/action_service";

const { DateTime } = luxon;

export const PALETTE = ["#6366f1", "#10b981", "#f59e0b", "#ec4899", "#0ea5e9", "#8b5cf6", "#ef4444"];

export class ShopDashboard extends Component {
    static template = "script_shop_management.ShopDashboard";
    static props = { ...standardActionServiceProps };

    setup() {
        this.orm = useService("orm");
        this.actionService = useService("action");
        this.periods = [
            { key: "today", label: _t("Today") },
            { key: "week", label: _t("This week") },
            { key: "month", label: _t("This month") },
            { key: "year", label: _t("This year") },
            { key: "custom", label: _t("Custom") },
        ];
        this.state = useState({
            shops: [],
            shop: null, // selected card, null while the cards are displayed
            period: "month",
            dateFrom: "",
            dateTo: "",
            data: null,
            loading: false,
        });
        this.timelineRef = useRef("timelineChart");
        this.shareRef = useRef("shareChart");
        this.expenseRef = useRef("expenseChart");
        this.topRef = useRef("topChart");
        this.charts = [];
        onWillStart(async () => {
            const [shops] = await Promise.all([
                this.orm.call("shop.dashboard", "get_shops", []),
                loadBundle("web.chartjs_lib"),
            ]);
            this.state.shops = shops;
        });
        useEffect(
            () => {
                this.renderCharts();
            },
            () => [this.state.data]
        );
        onWillUnmount(() => this.destroyCharts());
    }

    // ------------------------------------------------------------------ navigation

    async openShop(shop) {
        this.state.shop = shop;
        await this.selectPeriod(this.state.period);
    }

    backToShops() {
        this.destroyCharts();
        this.state.shop = null;
        this.state.data = null;
    }

    async selectPeriod(key) {
        this.state.period = key;
        const today = DateTime.local().startOf("day");
        const ranges = {
            today: [today, today],
            week: [today.startOf("week"), today.endOf("week").startOf("day")],
            month: [today.startOf("month"), today.endOf("month").startOf("day")],
            year: [today.startOf("year"), today.endOf("year").startOf("day")],
        };
        if (ranges[key]) {
            this.state.dateFrom = ranges[key][0].toISODate();
            this.state.dateTo = ranges[key][1].toISODate();
        }
        if (key !== "custom" || (this.state.dateFrom && this.state.dateTo)) {
            await this.loadData();
        }
    }

    async onDateChange(field, ev) {
        this.state[field] = ev.target.value;
        this.state.period = "custom";
        if (this.state.dateFrom && this.state.dateTo) {
            await this.loadData();
        }
    }

    async loadData() {
        this.state.loading = true;
        try {
            this.state.data = await this.orm.call("shop.dashboard", "get_data", [
                this.state.shop.id,
                this.state.dateFrom,
                this.state.dateTo,
                this.state.shop.website_id,
            ]);
        } finally {
            this.state.loading = false;
        }
    }

    money(value) {
        return formatMonetary(value, { currencyId: this.state.data.currency_id });
    }

    /** The "all shops" card: no single shop nor online shop selected. */
    get isAllShops() {
        return !this.state.shop.id && !this.state.shop.website_id;
    }

    /**
     * Open a list filtered on the selected shop.
     * `xmlid` is an action of this module, or a full "module.xmlid" of another one.
     * `filters` adds search filters, like {filter_online: 1} for the online orders only.
     */
    openList(xmlid, searchField, websiteField, filters = {}) {
        const shop = this.state.shop;
        let context = {};
        if (shop.website_id) {
            if (!websiteField) {
                return; // this list cannot be filtered on an online shop
            }
            context = { [`search_default_${websiteField}`]: shop.website_id };
        } else if (shop.id) {
            context = { [`search_default_${searchField}`]: shop.id };
        }
        for (const [name, value] of Object.entries(filters)) {
            context[`search_default_${name}`] = value;
        }
        const action = xmlid.includes(".") ? xmlid : `script_shop_management.${xmlid}`;
        this.actionService.doAction(action, { additionalContext: context });
    }

    /** Domain of the selected shop, on a model with a shop field (and an online shop field in the extensions). */
    get shopDomain() {
        const shop = this.state.shop;
        if (shop.website_id && !shop.id) {
            return [["shop_website_id", "=", shop.website_id]];
        }
        return shop.id ? [["shop_id", "=", shop.id]] : [];
    }

    /** Confirmed expenses of the selected shop over the selected period. */
    openExpenses() {
        this.actionService.doAction({
            type: "ir.actions.act_window",
            name: _t("Miscellaneous expenses"),
            res_model: "shop.expense",
            views: [[false, "list"], [false, "form"]],
            domain: [
                ["state", "=", "confirmed"],
                ["date", ">=", this.state.dateFrom],
                ["date", "<=", this.state.dateTo],
                ...this.shopDomain,
            ],
        });
    }

    /** Debts still to be paid (balance of today, not of the period): "receivable" or "payable". */
    openDebts(direction) {
        this.actionService.doAction({
            type: "ir.actions.act_window",
            name: direction === "receivable" ? _t("Customer Debts (To Receive)") : _t("Shop Debts (To Pay)"),
            res_model: "shop.debt",
            views: [[false, "list"], [false, "form"]],
            domain: [["direction", "=", direction], ["state", "in", ["open", "partial"]], ...this.shopDomain],
            context: { default_direction: direction },
        });
    }

    // ---------------------------------------------------------------------- charts

    get shareTitle() {
        return this.isAllShops ? _t("Turnover by shop") : _t("Best sellers share");
    }

    destroyCharts() {
        for (const chart of this.charts) {
            chart.destroy();
        }
        this.charts = [];
    }

    lineDataset(label, values, color, background) {
        return {
            label,
            data: values,
            borderColor: color,
            backgroundColor: background,
            fill: true,
            tension: 0.4,
            borderWidth: 3,
            pointRadius: 0,
            pointHoverRadius: 6,
        };
    }

    /** Curves of the first chart. `gradient` gives the background of a color. Extensions add their own curves. */
    getTimelineDatasets(data, gradient) {
        return [
            this.lineDataset(_t("Local turnover"), data.timeline.sales, PALETTE[0], gradient(PALETTE[0])),
            this.lineDataset(_t("Purchases"), data.timeline.purchases, PALETTE[2], gradient(PALETTE[2])),
            {
                ...this.lineDataset(_t("Miscellaneous expenses"), data.timeline.expenses, PALETTE[6], "transparent"),
                fill: false,
                borderDash: [6, 4],
                borderWidth: 2,
            },
        ];
    }

    /** Doughnut of {name, value} items; `format` writes the value in the tooltip. */
    addDoughnut(ref, items, format, colors = PALETTE) {
        if (!ref.el) {
            return;
        }
        this.charts.push(
            new Chart(ref.el, {
                type: "doughnut",
                data: {
                    labels: items.map((i) => i.name),
                    datasets: [
                        { data: items.map((i) => i.value), backgroundColor: colors, borderWidth: 0, hoverOffset: 8 },
                    ],
                },
                options: {
                    maintainAspectRatio: false,
                    cutout: "68%",
                    plugins: {
                        legend: { position: "bottom", labels: { usePointStyle: true } },
                        tooltip: { callbacks: { label: (item) => `${item.label}: ${format(item.parsed)}` } },
                    },
                },
            })
        );
    }

    renderCharts() {
        this.destroyCharts();
        const data = this.state.data;
        if (!data || !this.timelineRef.el || !window.Chart) {
            return;
        }
        const gridColor = "rgba(128, 128, 128, 0.15)";
        Chart.defaults.color = getComputedStyle(document.body).color || "#374151";
        Chart.defaults.font.family = getComputedStyle(document.body).fontFamily;
        const money = (value) => this.money(value);

        // Turnover, purchases and expenses: smooth curves
        const ctx = this.timelineRef.el.getContext("2d");
        const gradient = (color) => {
            const g = ctx.createLinearGradient(0, 0, 0, 300);
            g.addColorStop(0, color + "66");
            g.addColorStop(1, color + "00");
            return g;
        };
        this.charts.push(
            new Chart(this.timelineRef.el, {
                type: "line",
                data: { labels: data.timeline.labels, datasets: this.getTimelineDatasets(data, gradient) },
                options: {
                    maintainAspectRatio: false,
                    interaction: { mode: "index", intersect: false },
                    plugins: {
                        legend: { position: "top", align: "end", labels: { usePointStyle: true } },
                        tooltip: {
                            callbacks: { label: (item) => `${item.dataset.label}: ${money(item.parsed.y)}` },
                        },
                    },
                    scales: {
                        x: { grid: { display: false } },
                        y: { beginAtZero: true, grid: { color: gridColor }, border: { display: false } },
                    },
                },
            })
        );

        // Turnover by shop (all shops) or share of the best sellers (one shop), and expenses by type
        if (this.isAllShops) {
            this.addDoughnut(this.shareRef, data.by_shop.map((s) => ({ name: s.name, value: s.amount })), money);
        } else {
            this.addDoughnut(this.shareRef, data.top_products.map((p) => ({ name: p.name, value: p.qty })), String);
        }
        this.addDoughnut(this.expenseRef, data.expenses.by_type.map((t) => ({ name: t.name, value: t.amount })), money);

        // Best sellers: rounded horizontal bars
        this.charts.push(
            new Chart(this.topRef.el, {
                type: "bar",
                data: {
                    labels: data.top_products.map((p) => p.name),
                    datasets: [
                        {
                            data: data.top_products.map((p) => p.qty),
                            backgroundColor: PALETTE[1],
                            borderRadius: 8,
                            borderSkipped: false,
                            barThickness: 18,
                        },
                    ],
                },
                options: {
                    indexAxis: "y",
                    maintainAspectRatio: false,
                    plugins: { legend: { display: false } },
                    scales: {
                        x: { beginAtZero: true, ticks: { precision: 0 }, grid: { color: gridColor }, border: { display: false } },
                        y: { grid: { display: false } },
                    },
                },
            })
        );
    }
}

registry.category("actions").add("script_shop_management.dashboard", ShopDashboard);
