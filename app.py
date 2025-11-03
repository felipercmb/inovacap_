import os
import pandas as pd
import numpy as np
import streamlit as st

st.set_page_config(page_title="IEL • Inova+CAP — Dashboard", page_icon="📊", layout="wide")

# ---------- BRAND ----------
DARK = "#0B1F24"     # appbar
PRIMARY = "#0E2A32"  # titles
ACCENT  = "#00C389"  # green accent (Cred-like)
ACCENT_SOFT = "#00c38922"
MUTED   = "#6B7280"
SOFTBG  = "#0E2A3210"
BORDER  = "#0E2A3230"

# ---------- DATA ----------
SHEET_ID = "1VlklCZjmpNGJF2711GCdaPAYvdY8bSwiPTF5roAwCEQ"
TAB_SUCESSO = "Receitas e Despesas Inova+CAP (taxa de sucesso)"
TAB_ESCRITA = "Receitas e Despesas Inova+CAP (Escrita de projeto)"
CACHE_TTL = 90

# ---------- Styles ----------
st.markdown(f"""
<style>
:root {{ --primary:{PRIMARY}; --accent:{ACCENT}; --muted:{MUTED}; }}
* {{ font-family: 'Inter', system-ui, -apple-system, Segoe UI, Roboto, Ubuntu, Cantarell, 'Helvetica Neue', Arial; }}
.appbar {{
  background: linear-gradient(90deg, {DARK}, #10252B 60%, #123038);
  border:1px solid #0f2a30; border-radius:18px; padding:14px 16px; color:#E6F4F1;
  margin-bottom: 10px;
}}
.appbar h2 {{ margin:0; font-weight:800; letter-spacing:.2px; color:#E6F4F1; }}
.kpi-inline {{ display:flex; gap:18px; align-items:flex-end; flex-wrap:wrap; }}
.kpi-mini {{
  background: rgba(255,255,255,.06); border:1px solid rgba(255,255,255,.12);
  border-radius:12px; padding:10px 12px; min-width:180px;
}}
.kpi-mini .t {{ font-size:12px; opacity:.8; margin:0 0 4px 0; }}
.kpi-mini .v {{ font-size:20px; font-weight:900; color:#E6F4F1; margin:0; }}

.appbar-grid {{ display:grid; grid-template-columns: 1.4fr 2fr; gap:16px; }}
.appbar-right {{ display:flex; align-items:center; justify-content:flex-end; }}

.filterbar-wrap {{ display:flex; justify-content:center; margin: 8px 0 4px 0; }}
.filterbar {{
  display:flex; gap:10px; flex-wrap:wrap; align-items:center; justify-content:center;
  background:#fff; border:1px solid #e5e7eb; border-radius:12px; padding:10px 14px; width:min(1200px, 96%);
  box-shadow: 0 2px 8px rgba(0,0,0,.04);
}}
.filterbar .blk {{ display:flex; flex-direction:column; gap:6px; }}
.filterbar label {{ font-size:12px; color:#334155; }}
.filterbar .ctrl {{ min-width:220px; }}
.block-sep {{ height:26px; width:1px; background:#e5e7eb; margin:0 4px; }}

.section-title {{ font-size:16px; font-weight:800; margin: 10px 0 8px 0; color: var(--primary); }}
.kpi-grid {{ display:grid; gap:14px; grid-template-columns: repeat(3, minmax(0,1fr)); }}
.kpi-card {{ background:{SOFTBG}; border:1px solid {BORDER}; border-radius:16px; padding:16px 18px; }}
.kpi-card .t {{ font-size:13px; color:{MUTED}; }}
.kpi-card .v {{ font-size:28px; font-weight:900; color:{PRIMARY}; }}
.kpi-card .s {{ font-size:12px; color:{MUTED}; }}
.card {{ background:#fff; border:1px solid #e5e7eb; border-radius:16px; padding:12px 14px; }}

.grid-2 {{ display:grid; gap:12px; grid-template-columns: 1.2fr 1fr; }}
.grid-3 {{ display:grid; gap:12px; grid-template-columns: repeat(3, 1fr); }}

.hero-footer {{
  position:relative; margin-top:16px; border-radius:20px; overflow:hidden;
  background: radial-gradient(1000px 400px at 80% 120%, {ACCENT_SOFT}, transparent 70%),
              radial-gradient(900px 400px at 0% 100%, #0E2A3218, transparent 60%),
              linear-gradient(180deg, #ffffff, #f8fafc);
  border:1px solid #e5e7eb;
}}
.hero-inner {{ padding:28px; }}
.hero-title {{ font-size:20px; font-weight:900; color:var(--primary); margin:0 0 6px 0; }}
.hero-sub {{ font-size:13px; color:#475569; max-width:900px; }}
.hero-brand {{ display:flex; gap:10px; flex-wrap:wrap; margin-top:10px; }}
.hero-pill {{ background:#fff; border:1px solid #e5e7eb; border-radius:999px; padding:6px 12px; font-size:12px; }}
</style>
""", unsafe_allow_html=True)

# ---------- Helpers ----------
def format_money(v):
    try:
        return f"R$ {float(v):,.2f}".replace(",", "X").replace(".", ",").replace("X", ".")
    except:
        return "R$ 0,00"

def parse_money(val):
    if val is None: return 0.0
    if isinstance(val, (int, float, np.floating)): return float(val)
    s = str(val).strip().replace("R$", "").replace("\u00A0","").replace(" ","")
    s = s.replace(".", "").replace(",", ".")
    try: return float(s)
    except: return 0.0

def norm_status(s):
    if s is None: return "Pendente"
    s2 = str(s).strip().lower()
    if s2 in ["pago","paga","paid","recebido","recebida","sim","ok"]: return "Pago"
    if s2 in ["pendente","a pagar","a receber","nao","não","em aberto","open","aguardando"]: return "Pendente"
    return "Pendente"

def to_dt(s):
    if s is None or str(s).strip()=="": return pd.NaT
    x = str(s).strip()
    dt = pd.to_datetime(x, dayfirst=True, errors="coerce")
    if pd.isna(dt): dt = pd.to_datetime(x, errors="coerce")
    return dt

def parse_year(y_raw, date_raw):
    if y_raw is not None and str(y_raw).strip()!="":
        s = str(y_raw).strip().replace(",", "").replace(".", "")
        try:
            yi = int(s)
            if 0 <= yi < 100: return 2000 + yi
            if 1900 <= yi <= 2100: return yi
        except: pass
    if date_raw is not None and str(date_raw).strip()!="":
        dt = to_dt(date_raw)
        if pd.notna(dt):
            return int(dt.year)
    return None

@st.cache_data(ttl=CACHE_TTL, show_spinner=False)
def load_sheet(sheet_id: str, tab: str) -> pd.DataFrame:
    from urllib.parse import quote
    url = f"https://docs.google.com/spreadsheets/d/{sheet_id}/gviz/tq?tqx=out:csv&sheet={quote(tab)}"
    df = pd.read_csv(url, dtype=str).replace({np.nan: None})
    df.columns = [c.strip() for c in df.columns]
    return df

def pick_col(df, keys):
    if df is None or df.empty: return None
    cols = df.columns
    keys = [k.lower() for k in keys]
    def match(col):
        name = col.lower()
        return all(k in name for k in keys)
    for c in cols:
        if match(c): return c
    weak = {"obtida","paga","pagamento","de","da","do"}
    for c in cols:
        name = c.lower()
        if all((k in name) or (k in weak) for k in keys):
            return c
    return None

def find_common_cols(df):
    ano_col   = pick_col(df, ["ano"]) or pick_col(df, ["ano/","ano "]) or pick_col(df, ["ano"])
    proj_col  = pick_col(df, ["projeto"]) or pick_col(df, ["projeto","empresa"])
    emp_col   = pick_col(df, ["empresa"]) or pick_col(df, ["cliente"])
    parc_col  = pick_col(df, ["parceiro"])
    parc_num  = pick_col(df, ["parcela"]) or pick_col(df, ["nº","parcela"]) or pick_col(df, ["numero","parcela"])

    v_rec     = pick_col(df, ["valor","receita","obtida"]) or pick_col(df, ["valor","receita"])
    d_rec     = pick_col(df, ["data","pagamento","receita"]) or pick_col(df, ["data","receita"])
    s_rec     = pick_col(df, ["status","receita"]) or pick_col(df, ["status","entrada"])

    v_desp    = pick_col(df, ["valor","despesa","paga"]) or pick_col(df, ["valor","despesa"])
    d_desp    = pick_col(df, ["data","pagamento","despesa"]) or pick_col(df, ["data","despesa"])
    s_desp    = pick_col(df, ["status","despesa"]) or pick_col(df, ["status","saida"]) or pick_col(df, ["status","saída"])

    data_gen  = pick_col(df, ["data","pagamento"]) or pick_col(df, ["data"])

    return dict(
        ano=ano_col, projeto=proj_col, empresa=emp_col, parceiro=parc_col, parcela=parc_num,
        v_rec=v_rec, d_rec=d_rec or data_gen, s_rec=s_rec,
        v_desp=v_desp, d_desp=d_desp or data_gen, s_desp=s_desp
    )

def longify(df: pd.DataFrame, aba_nome: str) -> pd.DataFrame:
    if df is None or df.empty: return pd.DataFrame()
    cols = find_common_cols(df)
    out_rows = []
    for i, row in df.iterrows():
        base = {
            "Aba": aba_nome,
            "Projeto": row.get(cols["projeto"]) if cols["projeto"] else None,
            "Empresa": row.get(cols["empresa"]) if cols["empresa"] else None,
            "Parceiro": row.get(cols["parceiro"]) if cols["parceiro"] else None,
            "Parcela": row.get(cols["parcela"]) if cols["parcela"] else None,
        }
        ano = parse_year(row.get(cols["ano"]) if cols["ano"] else None,
                         row.get(cols["d_rec"]) if cols["d_rec"] else (row.get(cols['d_desp']) if cols['d_desp'] else None))
        base["Ano"] = ano

        val_rec = parse_money(row.get(cols["v_rec"])) if cols["v_rec"] else 0.0
        if val_rec and val_rec != 0.0:
            data_r = to_dt(row.get(cols["d_rec"])) if cols["d_rec"] else pd.NaT
            out_rows.append({
                **base,
                "Natureza": "Receita",
                "Valor": val_rec,
                "Status": norm_status(row.get(cols["s_rec"])) if cols["s_rec"] else "Pago",
                "Data Pagamento": row.get(cols["d_rec"]) if cols["d_rec"] else None,
                "Data": data_r,
                "Mes": data_r.month if pd.notna(data_r) else None,
            })

        val_d = parse_money(row.get(cols["v_desp"])) if cols["v_desp"] else 0.0
        if val_d and val_d != 0.0:
            data_d = to_dt(row.get(cols["d_desp"])) if cols["d_desp"] else pd.NaT
            out_rows.append({
                **base,
                "Natureza": "Despesa",
                "Valor": val_d,
                "Status": norm_status(row.get(cols["s_desp"])) if cols["s_desp"] else "Pago",
                "Data Pagamento": row.get(cols["d_desp"]) if cols["d_desp"] else None,
                "Data": data_d,
                "Mes": data_d.month if pd.notna(data_d) else None,
            })

    out = pd.DataFrame(out_rows)
    if out.empty: return out
    ent = out["Empresa"].fillna("")
    ent = np.where(ent=="", out["Parceiro"].fillna(""), ent)
    ent = np.where(ent=="", out["Projeto"].fillna(""), ent)
    out["Entidade"] = pd.Series(ent).replace("", "—")
    return out

# ---------- LOAD ----------
with st.spinner("Carregando dados..."):
    try:
        raw1 = load_sheet(SHEET_ID, TAB_SUCESSO)
    except Exception as e:
        st.error(f"Erro na aba 1: {e}")
        raw1 = pd.DataFrame()
    try:
        raw2 = load_sheet(SHEET_ID, TAB_ESCRITA)
    except Exception as e:
        st.error(f"Erro na aba 2: {e}")
        raw2 = pd.DataFrame()

df1 = longify(raw1, "Taxa de Sucesso")
df2 = longify(raw2, "Escrita de Projeto")
df_all = pd.concat([df1, df2], ignore_index=True)

# ---------- FILTERS STATE ----------
if "ent_sel" not in st.session_state: st.session_state["ent_sel"] = "Todas"
if "anos_sel" not in st.session_state: st.session_state["anos_sel"] = []
if "mes_sel" not in st.session_state: st.session_state["mes_sel"] = []
if "status_sel" not in st.session_state: st.session_state["status_sel"] = ["Pago","Pendente"]
if "nat_sel" not in st.session_state: st.session_state["nat_sel"] = ["Receita","Despesa"]
if "abas_sel" not in st.session_state: st.session_state["abas_sel"] = ["Taxa de Sucesso","Escrita de Projeto"]

abas_opts = ["Taxa de Sucesso","Escrita de Projeto"]
abas_sel = st.session_state["abas_sel"]

entidades = ["Todas"] + (sorted(df_all["Entidade"].dropna().unique().tolist()) if not df_all.empty else [])
ent_sel_prev = st.session_state["ent_sel"]
ent_sel = ent_sel_prev if ent_sel_prev in entidades else "Todas"

df_base_years = df_all[df_all["Aba"].isin(abas_sel)] if not df_all.empty else df_all
if ent_sel != "Todas":
    df_base_years = df_base_years[df_base_years["Entidade"]==ent_sel]
anos_disp = sorted([int(a) for a in df_base_years["Ano"].dropna().unique() if isinstance(a, int)])

if st.session_state["ent_sel"] != ent_sel:
    anos_default = anos_disp
else:
    anos_default = st.session_state["anos_sel"] if st.session_state["anos_sel"] else anos_disp

# ---------- APPBAR ----------
rec_total_all = df_all[df_all["Natureza"]=="Receita"]["Valor"].sum()
desp_total_all = df_all[df_all["Natureza"]=="Despesa"]["Valor"].sum()
lucro_all = rec_total_all - desp_total_all

st.markdown(f"""
<div class="appbar">
  <div class="appbar-grid">
    <div>
      <h2>IEL • Inova+CAP — Dashboard Financeiro</h2>
    </div>
    <div class="appbar-right">
      <div class="kpi-inline">
        <div class="kpi-mini">
          <div class="t">Receita Total (geral)</div>
          <div class="v">{format_money(rec_total_all)}</div>
        </div>
        <div class="kpi-mini">
          <div class="t">Despesa Total (geral)</div>
          <div class="v">{format_money(desp_total_all)}</div>
        </div>
        <div class="kpi-mini">
          <div class="t">Lucro (geral)</div>
          <div class="v">{format_money(lucro_all)}</div>
        </div>
      </div>
    </div>
  </div>
</div>
""", unsafe_allow_html=True)

# ---------- FILTERBAR ----------
st.markdown('<div class="filterbar-wrap"><div class="filterbar">', unsafe_allow_html=True)
col1, col2, col3, col4 = st.columns([2,2,2,3], gap="small")
with col1:
    on_sucesso = "Taxa de Sucesso" in abas_sel
    clicked_s = st.checkbox("Taxa de Sucesso", value=on_sucesso)
with col2:
    on_escrita = "Escrita de Projeto" in abas_sel
    clicked_e = st.checkbox("Escrita de Projeto", value=on_escrita)
with col3:
    ent_sel = st.selectbox("Empresa/Parceiro", entidades, index=entidades.index(ent_sel))
with col4:
    anos_sel = st.multiselect("Anos", anos_disp, default=anos_default, key="anos_ms")
st.markdown('</div></div>', unsafe_allow_html=True)

# status/natureza + meses
colA, colB, colC = st.columns([1,1,2], gap="small")
with colA:
    status_all = st.toggle("Pagos + Pendentes", value=(st.session_state["status_sel"]==["Pago","Pendente"]))
    status_sel = ["Pago","Pendente"] if status_all else st.multiselect("Status", ["Pago","Pendente"], default=["Pago"], key="status_ms")
with colB:
    nat_all = st.toggle("Receita + Despesa", value=(st.session_state["nat_sel"]==["Receita","Despesa"]))
    nat_sel = ["Receita","Despesa"] if nat_all else st.multiselect("Natureza", ["Receita","Despesa"], default=["Receita"], key="nat_ms")
with colC:
    mes_sel = st.multiselect("Meses", list(range(1,13)), default=st.session_state["mes_sel"], key="mes_ms")

# update state
st.session_state["abas_sel"] = [opt for opt, flag in [("Taxa de Sucesso", clicked_s), ("Escrita de Projeto", clicked_e)] if flag]
st.session_state["ent_sel"] = ent_sel
st.session_state["anos_sel"] = anos_sel
st.session_state["mes_sel"] = mes_sel
st.session_state["status_sel"] = status_sel
st.session_state["nat_sel"] = nat_sel
abas_sel = st.session_state["abas_sel"]

def apply_filters(df):
    out = df.copy()
    if abas_sel:
        out = out[out["Aba"].isin(abas_sel)]
    if ent_sel != "Todas":
        out = out[out["Entidade"] == ent_sel]
    if anos_sel:
        out = out[out["Ano"].isin(anos_sel)]
    if mes_sel:
        out = out[out["Mes"].isin(mes_sel)]
    if status_sel:
        out = out[out["Status"].isin(status_sel)]
    if nat_sel:
        out = out[out["Natureza"].isin(nat_sel)]
    return out

df_f = apply_filters(df_all)

# ---------- KPIs (filtro) ----------
st.markdown("<div class='section-title'>Indicadores</div>", unsafe_allow_html=True)
rec_total = df_f[df_f["Natureza"]=="Receita"]["Valor"].sum()
desp_total = df_f[df_f["Natureza"]=="Despesa"]["Valor"].sum()
lucro = rec_total - desp_total

c1, c2, c3 = st.columns(3)
for (c, label, val, sub) in [
    (c1, "Receita Total", rec_total, "Soma de 'Valor da receita obtida'"),
    (c2, "Despesa Total", desp_total, "Soma de 'Valor da despesa paga'"),
    (c3, "Lucro (Receita - Despesa)", lucro, "Receita total - Despesa total"),
]:
    with c:
        st.markdown(f"<div class='kpi-card'><div class='t'>{label}</div><div class='v'>{format_money(val)}</div><div class='s'>{sub}</div></div>", unsafe_allow_html=True)

# ---------- Charts ----------
import altair as alt
st.markdown("<div class='section-title'>Gráficos</div>", unsafe_allow_html=True)
if not df_f.empty:
    # Ensure Ano is string for bar chart
    annual = df_f.groupby(['Ano','Natureza'])['Valor'].sum().reset_index()
    annual['Ano'] = annual['Ano'].astype('Int64').astype(str)
    # main annual bar (stacked by natureza)
    bar = alt.Chart(annual).mark_bar(cornerRadiusTopLeft=6, cornerRadiusTopRight=6).encode(
        x=alt.X("Ano:N", title="Ano", sort=sorted(annual['Ano'].unique())),
        y=alt.Y("sum(Valor):Q", title="Valor (R$)"),
        color=alt.Color("Natureza:N", title="Tipo"),
        tooltip=[alt.Tooltip("Ano:N"), alt.Tooltip("Natureza:N"), alt.Tooltip("sum(Valor):Q", format=",.2f")]
    ).properties(height=340)

    # small horizontal bar: top entidades no filtro
    ent_group = df_f.groupby(["Entidade","Natureza"])["Valor"].sum().reset_index()
    top_ent = ent_group.sort_values("Valor", ascending=False).groupby("Natureza").head(8)
    top_ent['Valor'] = top_ent['Valor'].astype(float)

    hbar = alt.Chart(top_ent).mark_bar().encode(
        y=alt.Y("Entidade:N", sort='-x', title="Entidade"),
        x=alt.X("Valor:Q", title="Valor (R$)"),
        color=alt.Color("Natureza:N", legend=None),
        tooltip=[alt.Tooltip("Entidade:N"), alt.Tooltip("Natureza:N"), alt.Tooltip("Valor:Q", format=",.2f")]
    ).properties(height=340)

    colA, colB = st.columns([1.2, 1])
    with colA: st.altair_chart(bar.interactive(), use_container_width=True)
    with colB: st.altair_chart(hbar.interactive(), use_container_width=True)

    # monthly line
    if df_f["Data"].notna().any():
        monthly = df_f.dropna(subset=["Data"]).copy()
        monthly["AnoMes"] = monthly["Data"].dt.to_period("M").dt.to_timestamp()
        line = alt.Chart(monthly.groupby(["AnoMes","Natureza"])["Valor"].sum().reset_index()).mark_line(point=True, strokeWidth=3).encode(
            x=alt.X("AnoMes:T", title="Mês"),
            y=alt.Y("Valor:Q", title="Valor (R$)"),
            color=alt.Color("Natureza:N", title="Tipo"),
            tooltip=[alt.Tooltip("AnoMes:T", title="Mês"), alt.Tooltip("Natureza:N"), alt.Tooltip("Valor:Q", format=",.2f")]
        ).properties(height=300)
        st.altair_chart(line.interactive(), use_container_width=True)

# ---------- Table ----------
st.markdown("<div class='section-title'>Registros Detalhados</div>", unsafe_allow_html=True)
if not df_f.empty:
    show_cols = ["Aba","Ano","Mes","Natureza","Status","Valor","Entidade","Empresa","Parceiro","Projeto","Parcela","Data Pagamento"]
    for c in show_cols:
        if c not in df_f.columns: df_f[c] = None
    st.dataframe(df_f[show_cols].sort_values(["Ano","Mes","Natureza","Status","Entidade","Projeto","Parcela"], na_position="last"),
                 use_container_width=True, hide_index=True)

# ---------- Hero Footer (IEL) ----------
with st.container():
    st.markdown(f"""
    <div class="hero-footer">
      <div class="hero-inner">
        <div class="hero-title">IEL — Instituto Euvaldo Lodi • Programa Inove+Digital</div>
        <div class="hero-sub">
          Painel de acompanhamento financeiro do Inova+CAP, com estética aprimorada, appbar escura, KPIs em destaque
          e gráficos responsivos. Fonte de dados: Planilha Google vinculada (atualização automática a cada {CACHE_TTL}s).
        </div>
        <div class="hero-brand">
          <span class="hero-pill">IEL Goiás</span>
          <span class="hero-pill">Inove+Digital</span>
          <span class="hero-pill">Altair • Streamlit</span>
        </div>
      </div>
    </div>
    """, unsafe_allow_html=True)

st.caption("v4.7 — Appbar escura com KPIs, filtros compactos, barras corrigidas (Ano string), layout de gráficos semelhante ao exemplo.") 
