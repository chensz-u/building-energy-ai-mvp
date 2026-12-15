"use strict";
const $ = id => document.getElementById(id);
const text = (id, value) => { $(id).textContent = value; };
const snapshot = JSON.parse($("snapshot").textContent);
const form = $("query");
const dayButtons = new Map();
const pageSize = 5;
let report, points, hits, hitTimes, activeDay, page, revision = 0;
const monthDay = stamp => stamp.slice(5, 10).replace("-", "/");
const clock = stamp => stamp.slice(11, 16);
function add(parent, tag, value, cls) {
  const node = document.createElement(tag);
  if (value !== undefined) node.textContent = value;
  if (cls) node.className = cls;
  parent.append(node);
  return node;
}
function message(value) {
  $("notice").hidden = !value;
  text("notice", value);
}
async function getJson(url, options) {
  const response = await fetch(url, options);
  if (!response.ok) {
    if (response.status === 422) throw Error("请检查建筑 ID 和起止日期。");
    if (response.status === 503) throw Error("数据库尚未就绪，请检查 PostgreSQL 连接和配置。");
    throw Error("读取失败，请重试。HTTP " + response.status);
  }
  return response.json();
}
form.onsubmit = async event => {
  event.preventDefault();
  const fields = new FormData(form);
  const from = fields.get("from"), to = fields.get("to");
  ++revision;
  $("results").hidden = true;
  $("download").disabled = true;
  text("identity", "");
  if (from && to && from > to) return message("起始日期不能晚于结束日期。");
  message("正在查询读数…");
  $("apply").disabled = true;
  try {
    const data = await getJson("/v1/diagnosis/report", {
      method:"POST", headers:{"Content-Type":"application/json"},
      body:JSON.stringify({
        buildingId:fields.get("buildingId").trim(),
        startTime:from ? from + "T00:00:00Z" : null, endTime:to ? to + "T23:59:59.999999Z" : null,
      }),
    });
    render(data);
  } catch (error) {
    message(error.message);
  } finally {
    $("apply").disabled = false;
  }
};
function render(data) {
  if (!data.trend) {
    return message(data.status === "BUILDING_NOT_FOUND" ? "未找到该建筑，请检查建筑 ID。" : data.summary);
  }
  report = data;
  points = report.trend.points;
  hits = [...report.anomalies.anomalies].sort((a,b) => b.energy_kwh - a.energy_kwh);
  hitTimes = new Set(hits.map(row => row.timestamp));
  const range = points[0].date + "  —  " + points.at(-1).date + "  UTC";
  text("identity", report.trend.building_id + (snapshot ? "" : "  ·  " + range));
  text("period", range);
  const evidence = report.trend.evidence;
  text("energy", evidence.total_energy_kwh.toLocaleString("zh-CN",{minimumFractionDigits:2}));
  text("days", points.length + " 个有读数的 UTC 日期");
  text("samples", evidence.sample_count.toLocaleString("zh-CN"));
  text("hits", hits.length);
  text("threshold", "区间阈值 " + report.anomalies.evidence.threshold_kwh.toFixed(2) + " kWh");
  text("corr", report.weatherCorrelation?.pearson_correlation.toFixed(4) ?? "—");
  text("corrNote", report.weatherCorrelation ? "Pearson · 仅描述线性关联" : "样本不足或数值无变化");
  message(report.weatherCorrelation ? "" : report.summary);
  text("attribution", "");
  if (report.dataCoverage.doi) {
    const link = add($("attribution"), "a", "Building Data Genome Project 2 · CC BY 4.0");
    link.href = "https://doi.org/10.5281/zenodo.3887306";
    link.target = "_blank";
    link.rel = "noopener";
    $("attribution").append("  ·  原始季度样本按纽约当地时间划分，图表按 UTC 汇总。");
  }
  $("download").disabled = false;
  $("results").hidden = false;
  drawTrend();
  page = 0;
  const first = hits[0]?.timestamp.slice(0,10) ?? points[0].date;
  chooseDay(first, hits[0]?.timestamp);
}
function showPoint(point) {
  text("dayInfo", point.date + "  ·  " + point.sample_count + " 条读数");
  text("dayValue", point.energy_kwh.toFixed(2) + " kWh");
}
function drawTrend() {
  const dailyHits = new Set(hits.map(row => row.timestamp.slice(0,10)));
  dayButtons.clear();
  for (const id of ["bars","axis","labels"]) $(id).replaceChildren();
  const peak = Math.max(1, ...points.map(p => p.energy_kwh));
  const unit = Math.pow(10, Math.floor(Math.log10(peak / 5)));
  const top = 5 * Math.ceil(peak / 5 / unit) * unit;
  for (let i=0; i<=5; i++) {
    const line = add($("axis"), "div");
    line.style.top = i * 20 + "%";
    add(line, "span", +(top * (5-i)/5).toFixed(2));
  }
  $("plot").style.minWidth = points.length * 6 + "px";
  const labels = Math.min(6,points.length);
  for(let n=0; n<labels; n++){
    const frac = labels === 1 ? 0.5 : n/(labels-1);
    const label = add($("labels"), "span", monthDay(points[Math.round(frac*(points.length-1))].date));
    label.style.left = frac*100 + "%";
    label.style.transform = "translateX(-" + frac*100 + "%)";
  }
  points.forEach(point => {
    const button = add($("bars"), "button", undefined, "bar");
    button.title = point.date + " · " + point.energy_kwh + " kWh";
    button.setAttribute("aria-label",button.title);
    if (dailyHits.has(point.date)) button.dataset.hit = "";
    add(button,"b").style.height = (point.energy_kwh / top * 100) + "%";
    button.onclick = () => chooseDay(point.date);
    button.onmouseenter = button.onfocus = () => showPoint(point);
    button.onmouseleave = button.onblur = () => showPoint(activeDay);
    dayButtons.set(point.date,button);
  });
}
function drawRanking() {
  const list = $("list");
  list.replaceChildren();
  const pages = Math.ceil(hits.length/pageSize);
  if (!hits.length) add(list, "p", "所选时段没有超限读数。");
  hits.slice(page*pageSize,(page+1)*pageSize).forEach((hit,i) => {
    const button = add(list,"button",undefined,"entry");
    button.setAttribute("aria-pressed",hit.timestamp.slice(0,10) === activeDay.date);
    add(button,"span",String(page*pageSize+i+1).padStart(2,"0"));
    add(button,"time",monthDay(hit.timestamp)+"  "+clock(hit.timestamp));
    add(button,"i").style.setProperty("--size",hit.energy_kwh/hits[0].energy_kwh*100+"%");
    add(button,"b",hit.energy_kwh.toFixed(4));
    button.onclick = () => chooseDay(hit.timestamp.slice(0,10),hit.timestamp);
  });
  text("page",pages ? "第 " + (page+1) + " / " + pages + " 页" : "共 0 条");
  $("prev").disabled = page === 0;
  $("next").disabled = page+1 >= pages;
}
$("prev").onclick = () => { page--; drawRanking(); };
$("next").onclick = () => { page++; drawRanking(); };
async function chooseDay(day, timestamp) {
  const request = ++revision;
  activeDay = points.find(p => p.date === day);
  showPoint(activeDay);
  for (const [key,button] of dayButtons) button.setAttribute("aria-pressed",key === day);
  const scroller = $("plotScroll");
  scroller.scrollLeft = dayButtons.get(day).offsetLeft - scroller.clientWidth/2;
  drawRanking();
  text("selected",day + "  ·  小时读数");
  $("records").hidden = true;
  $("hours").replaceChildren();
  text("observation","");
  text("detailInfo","正在读取…");
  try {
    const params = new URLSearchParams({day,building_id:report.trend.building_id});
    const rows = snapshot ? snapshot.days[day] : await getJson("/v1/readings/day?" + params);
    if(request !== revision) return;
    const sum = rows.reduce((value,r) => value+r.energy_kwh,0);
    if(rows.length !== activeDay.sample_count || Math.abs(sum-activeDay.energy_kwh)>0.005001){
      text("detailInfo","读数已发生变化，请重新查询以更新统计。");
      return;
    }
    renderHours(rows,timestamp);
  } catch(error) {
    if(request === revision) text("detailInfo",error.message);
  }
}
function renderHours(rows, timestamp) {
  $("records").hidden = false;
  $("rows").replaceChildren();
  const peak = rows.reduce((x,y) => x.energy_kwh >= y.energy_kwh ? x : y);
  const chosen = timestamp ?? peak.timestamp;
  const regular = rows.every(r => r.timestamp.endsWith(":00:00Z"));
  const slots = regular ? Array.from({length:24},(_,i) => rows.find(r => +clock(r.timestamp).slice(0,2) === i)) : rows;
  text("detailInfo",rows.length+" 条读数 · 当日合计 "+activeDay.energy_kwh.toFixed(2)+" kWh · UTC");
  const container = $("hours");
  const buttons = [];
  let selected = 0;
  function highlight(i) {
    buttons.forEach((button,n) => button.setAttribute("aria-pressed",n === i));
    const row = slots[i];
    const label = regular ? String(i).padStart(2,"0")+":00" : row.timestamp.slice(11,-1);
    text("observation", label+" UTC    ·    "+(row
      ? row.energy_kwh.toFixed(4)+" kWh    ·    "+row.temperature_c.toFixed(2)+" °C"+(hitTimes.has(row.timestamp) ? "    ·    超出区间阈值" : "")
      : "无读数，未计入统计"));
  }
  slots.forEach((row,i) => {
    const button = add(container,"button",undefined,"hour");
    buttons.push(button);
    if(row?.timestamp === chosen) selected = i;
    const label = regular ? String(i).padStart(2,"0") : clock(row.timestamp);
    button.setAttribute("aria-label",label + (regular ? " 时 " : " ") + (row ? row.energy_kwh+" kWh" : "无读数"));
    if(!row) button.dataset.missing = "";
    else if(hitTimes.has(row.timestamp)) button.dataset.hit = "";
    add(button,"b").style.height = row && peak.energy_kwh ? 100*row.energy_kwh/peak.energy_kwh+"%" : "0";
    add(button,"span",label);
    button.onclick = () => { selected = i; highlight(i); };
    button.onmouseenter = button.onfocus = () => highlight(i);
    button.onmouseleave = button.onblur = () => highlight(selected);
  });
  highlight(selected);
  container.scrollLeft = buttons[selected].offsetLeft - container.offsetLeft - container.clientWidth/2;
  for(const row of rows){
    const tr = add($("rows"),"tr");
    for(const value of [row.timestamp.slice(11,-1),row.energy_kwh.toFixed(4),row.temperature_c.toFixed(2),hitTimes.has(row.timestamp)?"超限":"—"]) add(tr,"td",value);
  }
}
$("download").onclick = () => {
  const lines = points.map(p => [p.date,p.energy_kwh.toFixed(2),p.sample_count].join(","));
  const link = document.createElement("a");
  link.download = "energy-"+points[0].date+"-"+points.at(-1).date+".csv";
  link.href = URL.createObjectURL(new Blob([["date,energy_kwh,sample_count",...lines,""].join("\n")],{type:"text/csv"}));
  link.click();
  setTimeout(() => URL.revokeObjectURL(link.href), 1000);
};
if (snapshot) render(snapshot.report);
else {
  $("period").hidden = true;
  form.hidden = false;
  form.requestSubmit();
}
