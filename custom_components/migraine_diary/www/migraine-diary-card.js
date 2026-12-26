/*
 * Migraine diary cards for Home Assistant: migraine-diary-card (log with one tap)
 * and migraine-calendar-card (month overview). They come with the Migraine diary
 * integration and read the diary through its WebSocket commands (administrators
 * only). The cards make no network requests of their own.
 * MIT licence, https://github.com/the-cyberspace/ha-migraine-diary
 */
(() => {
  const MDC_VERSION = "0.3.0";
  const DOMAIN = "migraine_diary";

  const I18N = {
    en: {
      diary_name: "Migraine diary", diary_desc: "Start and end an episode, log intensity, triggers and medication with one tap.",
      cal_name: "Migraine calendar", cal_desc: "Month overview of headache days, migraine days and medication days.",
      no_episode: "No episode", since: "since {t}", days_free: "{n} days without headache", day_free: "1 day without headache", today_headache: "Headache today", streak_longest: "Longest stretch without headache: {n} days", streak_record: "New record: {n} days without headache", streak_milestone: "{n} days without headache: a milestone", streak_was: "previous record {n} days",
      going_on: "Episode going on", started: "Started {t}", start_migraine: "Migraine", start_headache: "Headache", end: "End episode",
      intensity: "Intensity", mild: "Mild", moderate: "Moderate", severe: "Severe", aura: "Aura", triggers: "Possible triggers", medication: "Medication taken",
      taken: "{m} logged at {t}", headache_days: "Headache days", migraine_days: "Migraine days", medication_days: "Medication days", in30: "last 30 days",
      overuse_none: "Below the limits", overuse_watch: "Close to a limit", overuse_at_limit: "At or over a limit", limit: "limit {n}",
      local: "Stored in Home Assistant only", not_advice: "Not medical advice", no_diary: "No migraine diary found. Add the Migraine diary integration first.",
      admin_only: "Only administrators can see the diary.", loading: "Loading…", error: "Could not load the diary: {e}",
      migraine: "Migraine", headache: "Headache", med_day: "Medication", prev: "Previous month", next: "Next month", this_month: "This month",
      top_triggers: "Most noted triggers (90 days)", none_noted: "None noted yet", day_none: "No headache logged on this day.", open: "going on",
      confirm_end: "End the episode now?", hours: "{h} h {m} min", minutes: "{m} min",
      sleep: "Sleep", stress: "Stress", skipped_meal: "Skipped meal", alcohol: "Alcohol", weather: "Weather", screen_time: "Screen time", menstruation: "Menstruation", smell: "Smell",
      cfg_diary: "Diary", cfg_name: "Title", cfg_language: "Language", cfg_show_meds: "Show medication", cfg_show_triggers: "Show triggers",
    },
    nl: {
      diary_name: "Migrainedagboek", diary_desc: "Start en beëindig een aanval, leg ernst, triggers en medicatie vast met één tik.",
      cal_name: "Migrainekalender", cal_desc: "Maandoverzicht van hoofdpijndagen, migrainedagen en medicatiedagen.",
      no_episode: "Geen aanval", since: "sinds {t}", days_free: "{n} dagen zonder hoofdpijn", day_free: "1 dag zonder hoofdpijn", today_headache: "Vandaag hoofdpijn", streak_longest: "Langste periode zonder hoofdpijn: {n} dagen", streak_record: "Nieuw record: {n} dagen zonder hoofdpijn", streak_milestone: "{n} dagen zonder hoofdpijn: een mijlpaal", streak_was: "vorig record {n} dagen",
      going_on: "Aanval bezig", started: "Begonnen {t}", start_migraine: "Migraine", start_headache: "Hoofdpijn", end: "Aanval voorbij",
      intensity: "Ernst", mild: "Licht", moderate: "Matig", severe: "Zwaar", aura: "Aura", triggers: "Mogelijke triggers", medication: "Medicatie genomen",
      taken: "{m} vastgelegd om {t}", headache_days: "Hoofdpijndagen", migraine_days: "Migrainedagen", medication_days: "Medicatiedagen", in30: "laatste 30 dagen",
      overuse_none: "Onder de grenzen", overuse_watch: "Dicht bij een grens", overuse_at_limit: "Op of over een grens", limit: "grens {n}",
      local: "Alleen opgeslagen in Home Assistant", not_advice: "Geen medisch advies", no_diary: "Geen migrainedagboek gevonden. Voeg eerst de integratie Migraine diary toe.",
      admin_only: "Alleen beheerders kunnen het dagboek zien.", loading: "Laden…", error: "Dagboek laden lukte niet: {e}",
      migraine: "Migraine", headache: "Hoofdpijn", med_day: "Medicatie", prev: "Vorige maand", next: "Volgende maand", this_month: "Deze maand",
      top_triggers: "Vaakst genoteerde triggers (90 dagen)", none_noted: "Nog niets genoteerd", day_none: "Geen hoofdpijn vastgelegd op deze dag.", open: "bezig",
      confirm_end: "Aanval nu beëindigen?", hours: "{h} u {m} min", minutes: "{m} min",
      sleep: "Slaap", stress: "Stress", skipped_meal: "Maaltijd overgeslagen", alcohol: "Alcohol", weather: "Weer", screen_time: "Schermtijd", menstruation: "Menstruatie", smell: "Geur",
      cfg_diary: "Dagboek", cfg_name: "Titel", cfg_language: "Taal", cfg_show_meds: "Medicatie tonen", cfg_show_triggers: "Triggers tonen",
    },
  };
  const pageLang = () => (document.documentElement.lang || navigator.language || "en");
  const langOf = (cfg, hass) => {
    const l = String((cfg && cfg.language) || (hass && hass.locale && hass.locale.language) || pageLang()).toLowerCase().split("-")[0];
    return I18N[l] ? l : "en";
  };
  const tr = (lang, key, vars) => {
    let s = (I18N[lang] && I18N[lang][key]) || I18N.en[key] || key;
    for (const [k, v] of Object.entries(vars || {})) s = s.replace(`{${k}}`, v);
    return s;
  };
  const esc = (s) => String(s == null ? "" : s).replace(/[&<>"']/g, (c) => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;" })[c]);
  const fmtTime = (iso, lang) => new Date(iso).toLocaleTimeString(lang, { hour: "2-digit", minute: "2-digit" });
  const fmtDay = (iso, lang) => new Date(iso).toLocaleDateString(lang, { weekday: "short", day: "numeric", month: "short" });
  const duration = (ms, lang) => {
    const m = Math.max(0, Math.round(ms / 60000));
    return m >= 60 ? tr(lang, "hours", { h: Math.floor(m / 60), m: m % 60 }) : tr(lang, "minutes", { m });
  };
  const trig = (lang, t) => (I18N[lang] && I18N[lang][t]) || (I18N.en[t]) || t;
  const isoDay = (d) => `${d.getFullYear()}-${String(d.getMonth() + 1).padStart(2, "0")}-${String(d.getDate()).padStart(2, "0")}`;

  // A quiet celebration of headache-free stretches: a new record, a milestone, or the longest stretch so far.
  const MILESTONES = [7, 14, 30, 60, 100, 200, 365];
  const streakLine = (s, t) => {
    const cur = s && s.days_since, prev = s && s.previous_longest_free, longest = s && s.longest_free;
    if (!(cur > 0)) return "";
    let icon = "", text = "", extra = "", cls = "";
    if (prev != null && prev >= 2 && cur > prev) { icon = "mdi:trophy-outline"; text = t("streak_record", { n: cur }); extra = t("streak_was", { n: prev }); cls = " record"; }
    else if (MILESTONES.includes(cur)) { icon = "mdi:flag-checkered"; text = t("streak_milestone", { n: cur }); cls = " record"; }
    else if (longest > cur) { icon = "mdi:calendar-star"; text = t("streak_longest", { n: longest }); }
    else return "";
    return `<div class="streak${cls}" role="status"><ha-icon icon="${icon}"></ha-icon><span>${esc(text)}${extra ? ` <span class="streak-was">(${esc(extra)})</span>` : ""}</span></div>`;
  };

  const STYLE = `
    :host { --tc-accent: var(--migraine-diary-accent-color, light-dark(#6B4E7A, #C3A6D2)); display: block; }
    /* tc-style 1: shared card style, see STYLE.md (keep identical in every card) */
    ha-card { box-sizing: border-box; height: 100%; overflow: hidden; padding: var(--ha-space-4, 16px); display: flex; flex-direction: column; gap: var(--ha-space-3, 12px); }
    .tc-head { display: flex; align-items: center; gap: var(--ha-space-3, 12px); min-width: 0; flex-wrap: wrap; }
    .tc-icon { flex: none; width: 36px; height: 36px; border-radius: var(--ha-border-radius-pill, 9999px); display: inline-flex; align-items: center; justify-content: center; color: var(--tc-accent); background: color-mix(in srgb, var(--tc-accent) 20%, transparent); --mdc-icon-size: 24px; }
    .tc-titles { flex: 1 1 160px; min-width: 0; display: flex; flex-direction: column; }
    .tc-title { font-size: var(--ha-font-size-l, 16px); font-weight: var(--ha-font-weight-medium, 500); line-height: var(--ha-line-height-condensed, 1.2); color: var(--primary-text-color); overflow: hidden; text-overflow: ellipsis; white-space: nowrap; }
    .tc-sub { font-size: var(--ha-font-size-s, 12px); line-height: var(--ha-line-height-condensed, 1.2); color: var(--secondary-text-color); margin-top: 2px; overflow-wrap: anywhere; }
    .tc-aside { display: flex; align-items: center; gap: var(--ha-space-2, 8px); flex-wrap: wrap; margin-left: auto; }
    .tc-msg { display: flex; align-items: center; gap: var(--ha-space-2, 8px); padding: var(--ha-space-2, 8px) 0; font-size: var(--ha-font-size-m, 14px); line-height: var(--ha-line-height-normal, 1.6); color: var(--secondary-text-color); }
    .tc-msg > ha-icon { flex: none; --mdc-icon-size: 24px; color: var(--secondary-text-color); }
    .tc-msg.warning > ha-icon { color: var(--warning-color, #ffa600); }
    .tc-msg.error > ha-icon { color: var(--error-color, #db4437); }
    .tc-btns { display: flex; flex-wrap: wrap; gap: 6px; }
    .tc-btn { display: inline-flex; align-items: center; justify-content: center; gap: 4px; height: 32px; min-width: 32px; box-sizing: border-box; padding: 0 12px; border-radius: var(--ha-border-radius-pill, 9999px); border: 1px solid var(--divider-color); background: none; color: var(--primary-text-color); font: inherit; font-size: var(--ha-font-size-s, 12px); cursor: pointer; }
    .tc-btn[aria-pressed="true"], .tc-btn[aria-selected="true"] { background: color-mix(in srgb, var(--tc-accent) 20%, transparent); border-color: color-mix(in srgb, var(--tc-accent) 60%, transparent); }
    .tc-btn > ha-icon { --mdc-icon-size: 18px; pointer-events: none; }
    :is(button, a, input, [tabindex]):focus-visible { outline: 2px solid var(--tc-accent); outline-offset: 2px; }
    .tc-legend { display: flex; flex-wrap: wrap; gap: 4px 16px; font-size: var(--ha-font-size-s, 12px); color: var(--secondary-text-color); }
    .tc-legend i { display: inline-block; width: 16px; height: 8px; border-radius: 2px; margin-right: 6px; vertical-align: middle; background: var(--tc-accent); }
    .tc-foot { display: flex; flex-wrap: wrap; justify-content: space-between; align-items: center; gap: 4px var(--ha-space-2, 8px); font-size: var(--ha-font-size-xs, 10px); line-height: 1.4; color: var(--secondary-text-color); }
    /* tc-style 1 end */
    .big-btns { display: grid; grid-template-columns: 1fr 1fr; gap: var(--ha-space-2, 8px); }
    .big-btn { display: flex; align-items: center; justify-content: center; gap: 8px; min-height: 48px; border-radius: var(--ha-border-radius-lg, 12px); border: 1px solid color-mix(in srgb, var(--tc-accent) 50%, transparent);
      background: color-mix(in srgb, var(--tc-accent) 14%, transparent); color: var(--primary-text-color); font: inherit; font-size: var(--ha-font-size-m, 14px); font-weight: var(--ha-font-weight-medium, 500); cursor: pointer; }
    .big-btn.end { grid-column: 1 / -1; }
    .big-btn ha-icon { --mdc-icon-size: 22px; color: var(--tc-accent); pointer-events: none; }
    .active { display: flex; flex-direction: column; gap: 4px; padding: var(--ha-space-3, 12px); border-radius: var(--ha-border-radius-lg, 12px); background: color-mix(in srgb, var(--tc-accent) 12%, transparent); }
    .active .timer { font-size: var(--ha-font-size-3xl, 28px); font-weight: var(--ha-font-weight-medium, 500); line-height: 1.1; font-variant-numeric: tabular-nums; color: var(--primary-text-color); }
    .active .meta { font-size: var(--ha-font-size-s, 12px); color: var(--secondary-text-color); }
    .group { display: flex; flex-direction: column; gap: 6px; }
    .group-label { font-size: var(--ha-font-size-s, 12px); color: var(--secondary-text-color); }
    .note { font-size: var(--ha-font-size-s, 12px); color: var(--secondary-text-color); }
    .note:empty { display: none; }
    .streak { display: flex; align-items: center; gap: var(--ha-space-2, 8px); font-size: var(--ha-font-size-s, 12px); color: var(--secondary-text-color); }
    .streak ha-icon { flex: none; --mdc-icon-size: 18px; color: var(--tc-accent); }
    .streak.record { padding: var(--ha-space-2, 8px) var(--ha-space-3, 12px); border-radius: var(--ha-border-radius-lg, 12px); background: color-mix(in srgb, var(--tc-accent) 12%, transparent); color: var(--primary-text-color); font-size: var(--ha-font-size-m, 14px); }
    .streak.record ha-icon { --mdc-icon-size: 22px; animation: streak-glow 2.4s ease-in-out 3; }
    .streak-was { color: var(--secondary-text-color); font-size: var(--ha-font-size-s, 12px); }
    @keyframes streak-glow { 0%, 100% { transform: scale(1); } 50% { transform: scale(1.15) rotate(-8deg); } }
    @media (prefers-reduced-motion: reduce) { .streak.record ha-icon { animation: none; } }
    .tiles { display: grid; grid-template-columns: repeat(auto-fill, minmax(120px, 1fr)); gap: var(--ha-space-2, 8px); }
    .tile { display: flex; flex-direction: column; gap: 2px; padding: var(--ha-space-2, 8px) var(--ha-space-3, 12px) var(--ha-space-3, 12px); border-radius: var(--ha-border-radius-lg, 12px); background: color-mix(in srgb, var(--primary-text-color) 4%, transparent); min-width: 0; }
    .tile-top { display: flex; align-items: center; gap: var(--ha-space-2, 8px); min-width: 0; }
    .tile-icon { flex: none; width: 28px; height: 28px; border-radius: var(--ha-border-radius-pill, 9999px); display: inline-flex; align-items: center; justify-content: center; color: var(--tc-accent); background: color-mix(in srgb, var(--tc-accent) 16%, transparent); --mdc-icon-size: 18px; }
    .tile-label { font-size: var(--ha-font-size-s, 12px); color: var(--secondary-text-color); overflow: hidden; text-overflow: ellipsis; white-space: nowrap; }
    .tile-value { font-size: var(--ha-font-size-2xl, 24px); font-weight: var(--ha-font-weight-medium, 500); line-height: 1.2; margin-top: 4px; font-variant-numeric: tabular-nums; color: var(--primary-text-color); }
    .tile-unit { font-size: var(--ha-font-size-s, 12px); font-weight: var(--ha-font-weight-normal, 400); color: var(--secondary-text-color); margin-left: 4px; }
    .active .meta .dot { display: inline-block; width: 8px; height: 8px; border-radius: 50%; margin-right: 6px; background: var(--tc-accent); animation: mdc-pulse 2s ease-in-out infinite; vertical-align: middle; }
    @keyframes mdc-pulse { 50% { opacity: 0.35; } }
    @media (prefers-reduced-motion: reduce) { .active .meta .dot { animation: none; } }
    .active { border-left: 4px solid var(--tc-accent); }
    .tile-extra { font-size: var(--ha-font-size-s, 12px); color: var(--secondary-text-color); }
    .bar { position: relative; height: 6px; border-radius: 3px; background: var(--divider-color); overflow: hidden; margin-top: 4px; }
    .bar i { position: absolute; inset: 0 auto 0 0; border-radius: inherit; background: var(--tc-accent); }
    .bar.watch i { background: var(--warning-color, #ffa600); }
    .bar.at_limit i { background: var(--error-color, #db4437); }
    .st { display: inline-flex; align-items: center; gap: 4px; font-size: var(--ha-font-size-s, 12px); }
    .st i { width: 8px; height: 8px; border-radius: 50%; background: var(--success-color, #43a047); }
    .st.watch { color: var(--warning-color, #ffa600); } .st.watch i { background: var(--warning-color, #ffa600); }
    .st.at_limit { color: var(--error-color, #db4437); } .st.at_limit i { background: var(--error-color, #db4437); }
    .nav { display: flex; align-items: center; gap: 4px; }
    .nav button { width: 32px; height: 32px; border-radius: 50%; border: 0; background: none; color: var(--primary-text-color); cursor: pointer; display: inline-flex; align-items: center; justify-content: center; }
    .month { display: grid; grid-template-columns: repeat(7, 1fr); gap: 4px; }
    .wd { text-align: center; font-size: var(--ha-font-size-xs, 10px); color: var(--secondary-text-color); text-transform: uppercase; }
    .day { position: relative; aspect-ratio: 1 / 1; min-height: 30px; border-radius: var(--ha-border-radius-md, 8px); border: 0; padding: 0; font: inherit; font-size: var(--ha-font-size-s, 12px); font-variant-numeric: tabular-nums;
      color: var(--primary-text-color); background: color-mix(in srgb, var(--primary-text-color) 4%, transparent); cursor: pointer; }
    .day.out { visibility: hidden; }
    .day.today { box-shadow: inset 0 0 0 2px color-mix(in srgb, var(--primary-text-color) 45%, transparent); }
    .day.future { opacity: .45; cursor: default; }
    .day.h1 { background: color-mix(in srgb, var(--tc-accent) 25%, transparent); }
    .day.h2 { background: color-mix(in srgb, var(--tc-accent) 50%, transparent); }
    .day.h3 { background: color-mix(in srgb, var(--tc-accent) 80%, transparent); color: var(--card-background-color, #fff); }
    .day.mig::after { content: ""; position: absolute; left: 4px; top: 4px; width: 6px; height: 6px; border-radius: 50%; background: currentColor; opacity: .8; }
    .day .pill { position: absolute; right: 3px; bottom: 2px; --mdc-icon-size: 12px; opacity: .9; }
    .day[aria-selected="true"] { outline: 2px solid var(--tc-accent); outline-offset: 1px; }
    .legend-sw { display: inline-block; width: 12px; height: 12px; border-radius: 3px; margin-right: 6px; vertical-align: middle; }
    .details { display: flex; flex-direction: column; gap: 6px; font-size: var(--ha-font-size-m, 14px); }
    .details .ep { display: flex; flex-direction: column; padding: var(--ha-space-2, 8px) var(--ha-space-3, 12px); border-radius: var(--ha-border-radius-lg, 12px); background: color-mix(in srgb, var(--primary-text-color) 4%, transparent); }
    .details .ep span { font-size: var(--ha-font-size-s, 12px); color: var(--secondary-text-color); }
    .trig { display: grid; grid-template-columns: minmax(80px, auto) 1fr auto; gap: 4px 8px; align-items: center; font-size: var(--ha-font-size-s, 12px); color: var(--secondary-text-color); }
    .trig .bar { margin: 0; }
  `;

  const ICON = "mdi:head-heart-outline";
  // One count tile: icon, label, big value and optional extra lines.
  const tile = (icon, label, value, extra) => `<div class="tile"><div class="tile-top"><span class="tile-icon"><ha-icon icon="${icon}"></ha-icon></span><span class="tile-label">${esc(label)}</span></div><span class="tile-value">${esc(value)}</span>${extra || ""}</div>`;
  const TILE_ICONS = { headache_days: "mdi:head-outline", migraine_days: "mdi:head-flash-outline", medication_days: "mdi:pill" };

  class Base extends HTMLElement {
    constructor() { super(); this.attachShadow({ mode: "open" }); this._data = null; this._diary = null; this._err = null; this._busy = false; }
    set hass(hass) {
      const first = !this._hass;
      this._hass = hass;
      if (first) this._load();
    }
    get hass() { return this._hass; }
    get lang() { return langOf(this._config, this._hass); }
    t(key, vars) { return tr(this.lang, key, vars); }
    connectedCallback() {
      this._timer = setInterval(() => this._tick(), 30000);
      if (this._hass && !this._unsub) this._subscribe();
    }
    disconnectedCallback() {
      clearInterval(this._timer);
      if (this._unsub) { this._unsub.then((u) => u && u()).catch(() => {}); this._unsub = null; }
    }
    _tick() { if (this._data && this._data.active) this._render(); }
    _subscribe() {
      if (!this._hass || this._unsub) return;
      // Refresh when the diary changes (from this card, a button, an action or another device).
      this._unsub = this._hass.connection.subscribeEvents((ev) => {
        if (!this._diary || ev.data.config_entry_id === this._diary.entry_id) this._reload();
      }, `${DOMAIN}_logged`).catch(() => null);
    }
    async _load() {
      this._subscribe();
      try {
        const res = await this._hass.callWS({ type: `${DOMAIN}/diaries` });
        const list = res.diaries || [];
        this._diary = list.find((d) => d.entry_id === this._config.entry_id) || list[0] || null;
        if (!this._diary) { this._err = "no_diary"; this._render(); return; }
        await this._reload();
      } catch (e) {
        this._err = e && e.code === "unauthorized" ? "admin_only" : String((e && e.message) || e);
        this._render();
      }
    }
    async _reload() {
      if (!this._diary) return;
      const d = this._month || new Date();
      try {
        this._data = await this._hass.callWS({ type: `${DOMAIN}/month`, entry_id: this._diary.entry_id, year: d.getFullYear(), month: d.getMonth() + 1 });
        this._err = null;
      } catch (e) { this._err = String((e && e.message) || e); }
      this._render();
    }
    async _call(service, data) {
      if (this._busy) return;
      this._busy = true;
      try { await this._hass.callService(DOMAIN, service, { config_entry_id: this._diary.entry_id, ...data }); }
      catch (e) { this._note = String((e && e.message) || e); }
      finally { this._busy = false; }
      await this._reload();
    }
    _msg() {
      if (this._err === "no_diary") return `<div class="tc-msg warning"><ha-icon icon="mdi:alert-outline"></ha-icon>${esc(this.t("no_diary"))}</div>`;
      if (this._err === "admin_only") return `<div class="tc-msg"><ha-icon icon="mdi:lock-outline"></ha-icon>${esc(this.t("admin_only"))}</div>`;
      if (this._err) return `<div class="tc-msg error"><ha-icon icon="mdi:alert-circle-outline"></ha-icon>${esc(this.t("error", { e: this._err }))}</div>`;
      if (!this._data) return `<div class="tc-msg"><ha-spinner size="small"></ha-spinner>${esc(this.t("loading"))}</div>`;
      return "";
    }
    _foot() { return `<div class="tc-foot"><span>${esc(this.t("local"))}</span><span>${esc(this.t("not_advice"))}</span></div>`; }
    getCardSize() { return 6; }
  }

  // ------------------------------------------------------------------ diary card
  class MigraineDiaryCard extends Base {
    static getConfigElement() { return document.createElement("migraine-diary-card-editor"); }
    static getStubConfig() { return { show_medication: true, show_triggers: true }; }
    setConfig(config) { this._config = { show_medication: true, show_triggers: true, ...(config || {}) }; if (this._hass) this._load(); }
    getGridOptions() { return { columns: 12, min_columns: 6, rows: "auto" }; }
    _render() {
      const lang = this.lang;
      const msg = this._msg();
      const d = this._data;
      const title = this._config.name || (this._diary && this._diary.title) || this.t("diary_name");
      let sub = "";
      let body = "";
      if (!msg && d) {
        const s = d.stats;
        const a = d.active;
        if (a) {
          sub = this.t("going_on");
          const ms = Date.now() - new Date(a.start).getTime();
          const intens = ["mild", "moderate", "severe"].map((k) => `<button class="tc-btn" data-int="${k}" aria-pressed="${a.intensity === k}">${esc(this.t(k))}</button>`).join("");
          const trigs = this._config.show_triggers ? (this._diary.triggers || []).map((k) => `<button class="tc-btn" data-trig="${esc(k)}" aria-pressed="${(a.triggers || []).includes(k)}">${esc(trig(lang, k))}</button>`).join("") : "";
          const meds = this._config.show_medication ? (this._diary.medications || []).map((m) => `<button class="tc-btn" data-med="${esc(m)}"><ha-icon icon="mdi:pill"></ha-icon>${esc(m)}</button>`).join("") : "";
          body += `<div class="active"><div class="meta"><span class="dot" aria-hidden="true"></span>${esc(this.t(a.type))} · ${esc(this.t("started", { t: fmtTime(a.start, lang) }))}</div><div class="timer">${esc(duration(ms, lang))}</div></div>
            <div class="group"><div class="group-label">${esc(this.t("intensity"))}</div><div class="tc-btns">${intens}<button class="tc-btn" data-aura aria-pressed="${!!a.aura}">${esc(this.t("aura"))}</button></div></div>
            ${trigs ? `<div class="group"><div class="group-label">${esc(this.t("triggers"))}</div><div class="tc-btns">${trigs}</div></div>` : ""}
            ${meds ? `<div class="group"><div class="group-label">${esc(this.t("medication"))}</div><div class="tc-btns">${meds}</div></div>` : ""}
            <div class="note" role="status">${esc(this._note || "")}</div>
            <div class="big-btns"><button class="big-btn end" data-end><ha-icon icon="mdi:head-check-outline"></ha-icon>${esc(this.t("end"))}</button></div>`;
        } else {
          sub = s.days_since === 0 ? this.t("today_headache") : s.days_since == null ? this.t("no_episode") : s.days_since === 1 ? this.t("day_free") : this.t("days_free", { n: s.days_since });
          body += streakLine(s, (k, v) => this.t(k, v));
          body += `<div class="big-btns">
              <button class="big-btn" data-start="migraine"><ha-icon icon="mdi:head-flash-outline"></ha-icon>${esc(this.t("start_migraine"))}</button>
              <button class="big-btn" data-start="headache"><ha-icon icon="mdi:head-alert-outline"></ha-icon>${esc(this.t("start_headache"))}</button></div>
            <div class="note" role="status">${esc(this._note || "")}</div>`;
        }
        const lvl = s.overuse;
        const lim = s.medication_days_10 ? 10 : (s.medication_days_15 ? 15 : 10);
        const in30 = `<span class="tile-extra">${esc(this.t("in30"))}</span>`;
        body += `<div class="tiles">
            ${tile(TILE_ICONS.headache_days, this.t("headache_days"), s.headache_days, in30)}
            ${tile(TILE_ICONS.migraine_days, this.t("migraine_days"), s.migraine_days, in30)}
            ${tile(TILE_ICONS.medication_days, this.t("medication_days"), s.medication_days, `<span class="st ${lvl}"><i></i>${esc(this.t("overuse_" + lvl))}</span>
              <div class="bar ${lvl}" role="progressbar" aria-label="${esc(this.t("medication_days"))}" aria-valuemin="0" aria-valuemax="${lim}" aria-valuenow="${s.medication_days}"><i style="width:${Math.min(100, (s.medication_days / lim) * 100)}%"></i></div>
              <span class="tile-extra">${esc(this.t("limit", { n: lim }))}</span>`)}</div>`;
      }
      this.shadowRoot.innerHTML = `<style>${STYLE}</style><ha-card>
        <div class="tc-head"><span class="tc-icon"><ha-icon icon="${ICON}"></ha-icon></span><div class="tc-titles"><span class="tc-title">${esc(title)}</span>${sub ? `<span class="tc-sub">${esc(sub)}</span>` : ""}</div></div>
        ${msg || body}${this._foot()}</ha-card>`;
      this._wire();
    }
    _wire() {
      const r = this.shadowRoot;
      const a = this._data && this._data.active;
      r.querySelectorAll("[data-start]").forEach((b) => b.addEventListener("click", () => { this._note = ""; this._call("start_episode", { type: b.dataset.start }); }));
      const end = r.querySelector("[data-end]");
      if (end) end.addEventListener("click", () => { if (confirm(this.t("confirm_end"))) { this._note = ""; this._call("end_episode", {}); } });
      r.querySelectorAll("[data-int]").forEach((b) => b.addEventListener("click", () => this._call("update_episode", { episode_id: a.id, intensity: b.dataset.int })));
      const aura = r.querySelector("[data-aura]");
      if (aura) aura.addEventListener("click", () => this._call("update_episode", { episode_id: a.id, aura: !a.aura }));
      r.querySelectorAll("[data-trig]").forEach((b) => b.addEventListener("click", () => {
        const cur = new Set(a.triggers || []);
        cur.has(b.dataset.trig) ? cur.delete(b.dataset.trig) : cur.add(b.dataset.trig);
        this._call("update_episode", { episode_id: a.id, triggers: [...cur] });
      }));
      r.querySelectorAll("[data-med]").forEach((b) => b.addEventListener("click", async () => {
        await this._call("log_medication", { name: b.dataset.med });
        this._note = this.t("taken", { m: b.dataset.med, t: fmtTime(new Date().toISOString(), this.lang) });
        this._render();
      }));
    }
  }

  // --------------------------------------------------------------- calendar card
  class MigraineCalendarCard extends Base {
    static getConfigElement() { return document.createElement("migraine-diary-card-editor"); }
    static getStubConfig() { return {}; }
    setConfig(config) { this._config = { ...(config || {}) }; if (this._hass) this._load(); }
    getGridOptions() { return { columns: 12, min_columns: 6, rows: "auto" }; }
    _render() {
      const lang = this.lang;
      const msg = this._msg();
      const m = this._month || new Date();
      const title = this._config.name || this.t("cal_name");
      const monthName = m.toLocaleDateString(lang, { month: "long", year: "numeric" });
      let body = "";
      if (!msg && this._data) {
        const d = this._data;
        const first = new Date(m.getFullYear(), m.getMonth(), 1);
        const lead = (first.getDay() + 6) % 7; // Monday first
        const n = new Date(m.getFullYear(), m.getMonth() + 1, 0).getDate();
        const today = isoDay(new Date());
        const wds = [...Array(7)].map((_, i) => new Date(2024, 0, 1 + i).toLocaleDateString(lang, { weekday: "narrow" }));
        let cells = wds.map((w) => `<span class="wd" aria-hidden="true">${esc(w)}</span>`).join("");
        cells += [...Array(lead)].map(() => `<span class="day out"></span>`).join("");
        let hd = 0, md = 0, medd = 0;
        for (let i = 1; i <= n; i++) {
          const key = isoDay(new Date(m.getFullYear(), m.getMonth(), i));
          const v = d.days[key];
          const cls = ["day"];
          if (v && v.intensity) { cls.push("h" + v.intensity); hd++; }
          if (v && v.migraine) { cls.push("mig"); md++; }
          if (v && v.meds && v.meds.length) medd++;
          if (key === today) cls.push("today");
          if (key > today) cls.push("future");
          const label = `${fmtDay(key + "T12:00", lang)}${v && v.intensity ? ", " + this.t(v.migraine ? "migraine" : "headache") + " " + this.t(["", "mild", "moderate", "severe"][v.intensity]) : ""}${v && v.meds && v.meds.length ? ", " + this.t("med_day") : ""}`;
          cells += `<button class="${cls.join(" ")}" data-day="${key}" aria-label="${esc(label)}" aria-selected="${this._sel === key}">${i}${v && v.meds && v.meds.length ? `<ha-icon class="pill" icon="mdi:pill"></ha-icon>` : ""}</button>`;
        }
        const trigs = Object.entries(d.triggers || {}).slice(0, 5);
        const maxT = trigs.length ? trigs[0][1] : 1;
        body += `<div class="tiles">
            ${tile(TILE_ICONS.headache_days, this.t("headache_days"), hd)}
            ${tile(TILE_ICONS.migraine_days, this.t("migraine_days"), md)}
            ${tile(TILE_ICONS.medication_days, this.t("medication_days"), medd)}</div>
          <div class="month" role="grid">${cells}</div>
          <div class="tc-legend"><span><span class="legend-sw" style="background:color-mix(in srgb, var(--tc-accent) 25%, transparent)"></span>${esc(this.t("mild"))}</span>
            <span><span class="legend-sw" style="background:color-mix(in srgb, var(--tc-accent) 50%, transparent)"></span>${esc(this.t("moderate"))}</span>
            <span><span class="legend-sw" style="background:color-mix(in srgb, var(--tc-accent) 80%, transparent)"></span>${esc(this.t("severe"))}</span>
            <span>● ${esc(this.t("migraine"))}</span><span><ha-icon icon="mdi:pill" style="--mdc-icon-size:12px"></ha-icon> ${esc(this.t("med_day"))}</span></div>
          ${this._sel ? this._details(this._sel) : ""}
          <div class="group"><div class="group-label">${esc(this.t("top_triggers"))}</div>${trigs.length ? `<div class="trig">${trigs.map(([k, c]) => `<span>${esc(trig(lang, k))}</span><div class="bar"><i style="width:${(c / maxT) * 100}%"></i></div><span>${c}</span>`).join("")}</div>` : `<span class="tile-extra">${esc(this.t("none_noted"))}</span>`}</div>`;
      }
      this.shadowRoot.innerHTML = `<style>${STYLE}</style><ha-card>
        <div class="tc-head"><span class="tc-icon"><ha-icon icon="mdi:calendar-heart"></ha-icon></span><div class="tc-titles"><span class="tc-title">${esc(title)}</span><span class="tc-sub">${esc(monthName)}</span></div>
          <div class="tc-aside nav"><button data-nav="-1" aria-label="${esc(this.t("prev"))}"><ha-icon icon="mdi:chevron-left"></ha-icon></button>${this._month ? `<button data-nav="0" aria-label="${esc(this.t("this_month"))}" title="${esc(this.t("this_month"))}"><ha-icon icon="mdi:calendar-today"></ha-icon></button>` : ""}<button data-nav="1" aria-label="${esc(this.t("next"))}"><ha-icon icon="mdi:chevron-right"></ha-icon></button></div></div>
        ${msg || body}${this._foot()}</ha-card>`;
      const r = this.shadowRoot;
      r.querySelectorAll("[data-nav]").forEach((b) => b.addEventListener("click", () => {
        const step = Number(b.dataset.nav);
        const cur = this._month || new Date();
        this._month = step === 0 ? null : new Date(cur.getFullYear(), cur.getMonth() + step, 1);
        this._sel = null; this._reload();
      }));
      r.querySelectorAll("[data-day]").forEach((b) => b.addEventListener("click", () => { this._sel = this._sel === b.dataset.day ? null : b.dataset.day; this._render(); }));
    }
    _details(day) {
      const lang = this.lang;
      const d = this._data;
      const eps = d.episodes.filter((e) => isoDay(new Date(e.start)) <= day && isoDay(new Date(e.end || Date.now())) >= day);
      const meds = d.intakes.filter((i) => isoDay(new Date(i.time)) === day);
      if (!eps.length && !meds.length) return `<div class="details"><span class="tile-extra">${esc(fmtDay(day + "T12:00", lang))}: ${esc(this.t("day_none"))}</span></div>`;
      return `<div class="details">${eps.map((e) => `<div class="ep"><b>${esc(this.t(e.type))} · ${esc(this.t(e.intensity))}${e.aura ? " · " + esc(this.t("aura")) : ""}</b>
          <span>${esc(fmtDay(e.start, lang))} ${esc(fmtTime(e.start, lang))} – ${e.end ? esc(fmtTime(e.end, lang)) + " (" + esc(duration(new Date(e.end) - new Date(e.start), lang)) + ")" : esc(this.t("open"))}</span>
          ${e.triggers && e.triggers.length ? `<span>${e.triggers.map((t) => esc(trig(lang, t))).join(", ")}</span>` : ""}</div>`).join("")}
        ${meds.map((i) => `<div class="ep"><b><ha-icon icon="mdi:pill" style="--mdc-icon-size:16px"></ha-icon> ${esc(i.name)}</b><span>${esc(fmtTime(i.time, lang))}</span></div>`).join("")}</div>`;
    }
  }

  // ---------------------------------------------------------------------- editor
  class MigraineDiaryCardEditor extends HTMLElement {
    setConfig(config) { this._config = { ...(config || {}) }; this._render(); }
    set hass(hass) {
      this._hass = hass;
      if (!this._diaries) {
        this._diaries = [];
        hass.callWS({ type: `${DOMAIN}/diaries` }).then((r) => { this._diaries = r.diaries || []; this._render(); }).catch(() => {});
      }
      if (this._form) this._form.hass = hass;
    }
    _render() {
      if (!this._hass || !this._config) return;
      const lang = langOf(this._config, this._hass);
      const isDiary = this._config.type === "custom:migraine-diary-card";
      const schema = [
        { name: "entry_id", selector: { select: { mode: "dropdown", options: (this._diaries || []).map((d) => ({ value: d.entry_id, label: d.title })) } } },
        { name: "name", selector: { text: {} } },
        { name: "language", selector: { select: { mode: "dropdown", options: [{ value: "en", label: "English" }, { value: "nl", label: "Nederlands" }] } } },
        ...(isDiary ? [{ name: "show_medication", selector: { boolean: {} } }, { name: "show_triggers", selector: { boolean: {} } }] : []),
      ];
      const labels = { entry_id: "cfg_diary", name: "cfg_name", language: "cfg_language", show_medication: "cfg_show_meds", show_triggers: "cfg_show_triggers" };
      if (!this._form) {
        this._form = document.createElement("ha-form");
        this._form.computeLabel = (s) => tr(lang, labels[s.name]);
        this._form.addEventListener("value-changed", (ev) => {
          this._config = { ...this._config, ...ev.detail.value };
          for (const k of Object.keys(this._config)) if (this._config[k] === "" || this._config[k] == null) delete this._config[k];
          this.dispatchEvent(new CustomEvent("config-changed", { detail: { config: this._config }, bubbles: true, composed: true }));
        });
        this.appendChild(this._form);
      }
      this._form.hass = this._hass;
      this._form.schema = schema;
      this._form.data = this._config;
    }
  }

  const define = (tag, cls) => { if (!customElements.get(tag)) customElements.define(tag, cls); };
  define("migraine-diary-card", MigraineDiaryCard);
  define("migraine-calendar-card", MigraineCalendarCard);
  define("migraine-diary-card-editor", MigraineDiaryCardEditor);
  window.customCards = window.customCards || [];
  const pl = langOf({}, null);
  for (const [type, n, ds] of [["migraine-diary-card", "diary_name", "diary_desc"], ["migraine-calendar-card", "cal_name", "cal_desc"]]) {
    if (!window.customCards.some((c) => c.type === type)) {
      window.customCards.push({ type, name: tr(pl, n), description: tr(pl, ds), preview: false, documentationURL: "https://github.com/the-cyberspace/ha-migraine-diary" });
    }
  }
  if (typeof globalThis !== "undefined" && globalThis.__MDC_TEST__) globalThis.__MDC_TEST__.helpers = { tr, langOf, duration, isoDay, I18N };
  console.info(`%c MIGRAINE-DIARY-CARD %c ${MDC_VERSION} `, "color:#fff;background:#6B4E7A;font-weight:600", "color:#6B4E7A;background:#fff");
})();
