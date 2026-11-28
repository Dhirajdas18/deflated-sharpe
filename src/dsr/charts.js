(() => {
  const D = JSON.parse(document.getElementById("dsr-charts").textContent);
  const css = (v) => getComputedStyle(document.documentElement).getPropertyValue(v).trim();
  const base = (id, x, y, extra = {}) => Object.assign({ margin: { l: 56, r: 16, t: 8, b: 64 },
    paper_bgcolor: css("--surface"), plot_bgcolor: css("--surface"), font: { color: css("--text-2"), size: 12 },
    xaxis: Object.assign({ gridcolor: css("--grid"), zerolinecolor: css("--text-2") }, x),
    yaxis: Object.assign({ gridcolor: css("--grid"), automargin: true }, y),
    // legend sits below the x-axis title on every chart height, phones included
    legend: { orientation: "h", yanchor: "top", y: -76 / Math.max(document.getElementById(id).clientHeight - 96, 1) } },
    extra);
  const cfg = { displaylogo: false, responsive: true };
  const pct = (v) => 100 * v;
  // dashed vertical reference line across the plot, with a short label at the top
  const vline = (x, text) => ({
    shapes: [{ type: "line", xref: "x", yref: "paper", x0: x, x1: x, y0: 0, y1: 1,
               line: { color: css("--text-2"), width: 1, dash: "dash" } }],
    annotations: [{ xref: "x", yref: "paper", x, y: 1, yanchor: "bottom", xanchor: "left", text,
                    showarrow: false, font: { size: 11, color: css("--text-2") } }] });
  const hbar = (name, y, x, color, hover) => ({ type: "bar", orientation: "h", name, y, x,
    marker: { color }, hovertemplate: hover + "<extra>" + name + "</extra>" });
  function draw() {
    const colors = [css("--accent"), css("--accent-2"), css("--green"), css("--violet"), css("--muted")];
    const rev = { autorange: "reversed" };

    const cases = D.cal.map((r) => r.case);
    Plotly.react("c-fooled", [
      hbar("deflated ≥ 0.95", cases, D.cal.map((r) => pct(r.false_pass)), colors[0], "%{y}: %{x:.1f}% passed"),
      hbar("95% quantile bar", cases, D.cal.map((r) => pct(r.qbar_false_pass)), colors[1], "%{y}: %{x:.1f}% passed")],
      base("c-fooled", { title: "No-edge searches whose best strategy passed (%)", rangemode: "tozero" }, rev,
           Object.assign({ barmode: "group", margin: { l: 56, r: 16, t: 24, b: 64 } }, vline(5, "5% target"))), cfg);

    const ways = Object.keys(D.ways), tc = D.trials.map((r) => r.case);
    Plotly.react("c-copies", ways.map((w, i) => hbar(D.ways[w], tc, D.trials.map((r) => pct(r["pass_" + w])), colors[i],
      "%{y}: %{x:.1f}% fooled")),
      base("c-copies", { title: "No-edge searches fooled (%)", rangemode: "tozero" }, rev,
           Object.assign({ barmode: "group", margin: { l: 56, r: 16, t: 24, b: 64 } }, vline(5, "5% target"))), cfg);

    const amt = D.costs.filter((r) => r.style === "intraday").map((r) => `${r.capital} in ${r.k}`);
    Plotly.react("c-costs", [["delivery", "overnight (delivery)"], ["intraday", "intraday"]].map(([s, name], i) =>
      hbar(name, amt, D.costs.filter((r) => r.style === s).map((r) => pct(r.round_trip)), colors[i],
           "%{y}: %{x:.2f}% a round trip")),
      base("c-costs", { title: "Cost of one round trip (% of the amount)", rangemode: "tozero" }, rev, { barmode: "group" }), cfg);

    const rules = D.search.top10.map(([n]) => n);
    const periods = [["2014–2019", D.search.top10.map(([, v]) => v)]].concat(
      Object.entries(D.search.checks).map(([k, c]) => [k.replace(" - ", "–"), c.top10_sharpe]));
    Plotly.react("c-search", periods.map(([name, v], i) => hbar(name, rules, v, colors[i], "%{y}: Sharpe %{x:.2f}")),
      base("c-search", { title: "Annual Sharpe after costs, against the top-200 basket" }, rev,
           Object.assign({ barmode: "group", margin: { l: 56, r: 16, t: 24, b: 64 } },
                         vline(D.search.bar, `luck bar ${D.search.bar.toFixed(2)}`))), cfg);

    const sh = [...new Set(D.paper.map((r) => r.sharpe))];
    Plotly.react("c-paper", [[1, "1 rule"], [136, "best of 136"]].map(([n, name], i) => ({
      x: sh, y: sh.map((s) => D.paper.find((r) => r.sharpe === s && r.tries === n).years), mode: "lines+markers", name,
      line: { color: colors[i], width: 2 }, marker: { size: 7 },
      hovertemplate: "Sharpe %{x}: %{y:.1f} years<extra>" + name + "</extra>" })),
      base("c-paper", { title: "Annual Sharpe ratio", tickvals: sh }, { title: "Years of results needed (log scale)", type: "log" }), cfg);
  }
  matchMedia("(prefers-color-scheme: dark)").addEventListener("change", draw);  // colours follow the theme
  draw();
})();
