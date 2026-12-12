import React, { useState } from "react";
import { DataComponent, EvidenceChart, useDataApp, useDashboardTabs } from "../../data-app-public.jsx";
import "./dashboard.css";

const periods = Array.from({ length: 12 }, (_, i) => `${2023 + Math.floor(i / 4)} Q${i % 4 + 1}`);
const scopes = [
  ["total", "All Federal IDR"],
  ["emergency_nonemergency", "Emergency / non-emergency"],
  ["air_ambulance", "Air ambulance"],
];
const count = n => new Intl.NumberFormat("en-US").format(n ?? 0);
const short = n => new Intl.NumberFormat("en-US", { notation: "compact", maximumFractionDigits: 2 }).format(n ?? 0);
const percent = n => n == null ? "—" : `${(n * 100).toFixed(1)}%`;
const usd = n => n == null ? "—" : new Intl.NumberFormat("en-US", { style: "currency", currency: "USD", maximumFractionDigits: 0 }).format(n);

function Select({ label, value, choices, onChange }) {
  return <label className="idr-select"><span>{label}</span><select value={value} onChange={e => onChange(e.target.value)}>
    {choices.map(([key, text]) => <option key={key} value={key}>{text}</option>)}
  </select></label>;
}

function Heading({ index, title, subtitle, children }) {
  return <header className="idr-heading"><div><small>{index}</small><h2>{title}</h2><p>{subtitle}</p></div><div className="idr-controls">{children}</div></header>;
}

function Stat({ id, queryId, label, value, detail, rows, displayRows }) {
  return <DataComponent id={id} queryId={queryId} title={label} kind="metric" variant="plain"
    sourceRows={rows} displayRows={displayRows || rows}>
    <div className="idr-stat" data-reviewed-rows><strong>{value}</strong><span>{detail}</span></div>
  </DataComponent>;
}

function Trend({ id, queryId, title, rows, sourceRows, spec, height = 320 }) {
  return <div className="idr-plot"><EvidenceChart id={id} queryId={queryId} title={title}
    variant="plain" spec={spec} rows={rows} sourceRows={sourceRows || rows} height={height} /></div>;
}

function Overview({ rows }) {
  const [scope, setScope] = useState("total");
  const selected = rows.filter(row => row.scope === scope).sort((a, b) => periods.indexOf(a.period) - periods.indexOf(b.period));
  const latest = selected.at(-1);
  return <section>
    <Heading index="01 / Overview" title="Dispute activity" subtitle="Published quarterly counts · 2023 Q1–2025 Q4">
      <Select label="Scope" value={scope} choices={scopes} onChange={setScope} />
    </Heading>
    <div className="idr-stat-grid">
      <Stat id="starts" queryId="publisher" label="Disputes started" value={short(latest?.initiations)} detail={`${latest?.period} · ${count(latest?.initiations)} reported`} rows={selected} displayRows={[latest]} />
      <Stat id="closed" queryId="publisher" label="Disputes closed" value={short(latest?.closures)} detail={`${latest?.period} · ${count(latest?.closures)} reported`} rows={selected} displayRows={[latest]} />
      <Stat id="decisions" queryId="publisher" label="Payment decisions" value={short(latest?.payment_determinations)} detail={`${latest?.period} · ${count(latest?.payment_determinations)} reported`} rows={selected} displayRows={[latest]} />
    </div>
    <Trend id="activity-trend" queryId="publisher" title="Quarterly activity" rows={selected}
      spec={{ type: "line", x: "period", y: "initiations", fields: ["initiations", "closures", "payment_determinations"], showLegend: true, startAtZero: true, showXAxisLabel: false, showYAxisLabel: false }} />
    <p className="idr-note">Closures may come from earlier starts.</p>
  </section>;
}

function Services({ rows }) {
  const [period, setPeriod] = useState("2025 Q4");
  const [category, setCategory] = useState("emergency_nonemergency");
  const cohort = rows.filter(row => row.period === period && row.category === category && row.dimension === "service_code");
  const top = cohort.filter(row => row.bucket_kind === "recorded" && row.value_bucket)
    .sort((a, b) => b.line_rows - a.line_rows).slice(0, 10).map(row => ({ ...row, code: row.value_bucket }));
  const total = cohort[0]?.denominator_lines || 0;
  const other = cohort.filter(row => row.bucket_kind === "other_recorded").reduce((sum, row) => sum + row.line_rows, 0);
  const missing = cohort.filter(row => row.bucket_kind === "missing_or_marked").reduce((sum, row) => sum + row.line_rows, 0);
  return <section>
    <Heading index="02 / Service mix" title="Where the lines sit" subtitle="Observed PUF service lines · published service codes">
      <Select label="Quarter" value={period} choices={periods.map(p => [p, p])} onChange={setPeriod} />
      <Select label="Category" value={category} choices={scopes.slice(1)} onChange={setCategory} />
    </Heading>
    <div className="idr-two-col">
      <Trend id="service-codes" queryId="service_mix" title="Top recorded service codes" rows={top} sourceRows={cohort} height={460}
        spec={{ type: "rankedList", x: "code", y: "line_rows", sortOrder: "descending", initialVisibleCount: 10, showXAxisLabel: false, showYAxisLabel: false }} />
      <div className="idr-aside">
        <Stat id="service-lines" queryId="service_mix" label="Service lines" value={short(total)} detail={`${count(total)} in this quarter/category`} rows={cohort} />
        <Stat id="service-other" queryId="service_mix" label="Other recorded codes" value={percent(total ? other / total : null)} detail={`${count(other)} lines`} rows={cohort} />
        <Stat id="service-missing" queryId="service_mix" label="Missing / marked code" value={percent(total ? missing / total : null)} detail={`${count(missing)} lines`} rows={cohort} />
      </div>
    </div>
  </section>;
}

function Outcomes({ rows }) {
  const [category, setCategory] = useState("emergency_nonemergency");
  const selected = rows.filter(row => row.category === category && periods.includes(row.period))
    .sort((a, b) => periods.indexOf(a.period) - periods.indexOf(b.period));
  const latest = selected.at(-1);
  const parents = selected.reduce((sum, row) => sum + row.all_parents, 0);
  const directional = selected.reduce((sum, row) => sum + row.directional_parents, 0);
  return <section>
    <Heading index="03 / Outcomes" title="Which offer was selected" subtitle="PUF parent observations · recognized payer/provider decisions">
      <Select label="Category" value={category} choices={scopes.slice(1)} onChange={setCategory} />
    </Heading>
    <div className="idr-stat-grid">
      <Stat id="provider-share" queryId="outcomes" label="Provider share" value={percent(latest?.provider_rate)} detail={`${latest?.period} · ${count(latest?.directional_parents)} directional decisions`} rows={selected} displayRows={[latest]} />
      <Stat id="payer-share" queryId="outcomes" label="Payer share" value={percent(latest?.payer_rate)} detail="Latest quarter · directional decisions" rows={selected} displayRows={[latest]} />
      <Stat id="directional-coverage" queryId="outcomes" label="Directional coverage" value={percent(parents ? directional / parents : null)} detail={`${count(directional)} of ${count(parents)} period observations`} rows={selected} />
    </div>
    <Trend id="outcome-trend" queryId="outcomes" title="Provider share by quarter" rows={selected}
      spec={{ type: "line", x: "period", y: "provider_rate", startAtZero: true, showLegend: false, showXAxisLabel: false, showYAxisLabel: false }} />
    <p className="idr-note">Split and missing/other outcomes are outside the directional share.</p>
  </section>;
}

function Reimbursement({ distributions, coverage }) {
  const [metric, setMetric] = useState("offer_gap_abs_usd");
  const rows = distributions.filter(row => row.metric === metric && periods.includes(row.period))
    .sort((a, b) => periods.indexOf(a.period) - periods.indexOf(b.period));
  const eligible = coverage.filter(row => row.metric === metric && periods.includes(row.period));
  const latest = rows.at(-1);
  const lastCoverage = eligible.find(row => row.period === latest?.period);
  const dollars = metric === "offer_gap_abs_usd";
  return <section>
    <Heading index="04 / Reimbursement" title="Recorded offer differences" subtitle="Single-item QPA/offers rows · 2023 Q3–2025 Q4">
      <Select label="Measure" value={metric} choices={[["offer_gap_abs_usd", "Absolute offer gap · USD"], ["prevailing_to_qpa_ratio", "Selected offer / QPA"]]} onChange={setMetric} />
    </Heading>
    <div className="idr-stat-grid">
      <Stat id="financial-median" queryId="financial" label="Latest median" value={dollars ? usd(latest?.median) : `${latest?.median?.toFixed(2)}×`} detail={`${latest?.period} · ${count(latest?.eligible_rows)} eligible rows`} rows={rows} displayRows={[latest]} />
      <Stat id="financial-p90" queryId="financial" label="90th percentile" value={dollars ? usd(latest?.p90) : `${latest?.p90?.toFixed(2)}×`} detail="Latest quarter · eligible rows" rows={rows} displayRows={[latest]} />
      <Stat id="financial-coverage" queryId="coverage" label="Comparable-row coverage" value={percent(lastCoverage?.coverage)} detail={`${count(lastCoverage?.eligible_rows)} / ${count(lastCoverage?.denominator_rows)} Single rows`} rows={eligible} displayRows={lastCoverage ? [lastCoverage] : []} />
    </div>
    <Trend id="financial-trend" queryId="financial" title="Median by quarter" rows={rows}
      spec={{ type: "line", x: "period", y: "median", startAtZero: true, showLegend: false, showXAxisLabel: false, showYAxisLabel: false }} />
    <p className="idr-note">Quarter medians use separate eligible rows. An offer gap is not an amount paid.</p>
  </section>;
}

export function DashboardContent() {
  const { activeTabId } = useDashboardTabs([
    { id: "overview", label: "Overview", filterIds: [] },
    { id: "services", label: "Service mix", filterIds: [] },
    { id: "outcomes", label: "Outcomes", filterIds: [] },
    { id: "reimbursement", label: "Reimbursement", filterIds: [] },
  ]);
  const { reviewedRows } = useDataApp();
  return <article className="idr-dashboard">
    {activeTabId === "services" ? <Services rows={reviewedRows("service_mix")} />
      : activeTabId === "outcomes" ? <Outcomes rows={reviewedRows("outcomes")} />
      : activeTabId === "reimbursement" ? <Reimbursement distributions={reviewedRows("financial")} coverage={reviewedRows("coverage")} />
      : <Overview rows={reviewedRows("publisher")} />}
    <footer className="idr-footer">CMS Federal IDR · Selected portal snapshot · Descriptive local analysis</footer>
  </article>;
}
