import pandas as pd
import geopandas as gpd
import plotly.express as px
import plotly.graph_objects as go
from pathlib import Path
import sys

# --- PFADE ---
REPORT_DIR = Path(__file__).resolve().parents[1]
PROCESSED = REPORT_DIR / "data" / "processed"

files_to_check = [
    PROCESSED / "analyse_datenluecken.csv",
    PROCESSED / "analyse_gaps_kreise.csv",
    PROCESSED / "bayern_kreise_2023.geojson"
]

for f in files_to_check:
    if not f.exists():
        print(f"❌ FEHLER: Die Datei wurde nicht gefunden:\n{f}")
        sys.exit(1)

print("✅ Alle Dateien gefunden. Lade Daten...")

# --- DESIGN & FARBEN (LIGHT MODE) ---
FONT = "Inter, Helvetica Neue, Arial, sans-serif"
COLOR_BG_PAGE = "#fafafa"
COLOR_CARD_BG = "#ffffff"
COLOR_TEXT_MAIN = "#1a1a1a"
COLOR_TEXT_GREY = "#666666"
COLOR_PURPLE_LIGHT = "#b39ddb"
COLOR_PURPLE_DARK = "#7e57c2"

# --- DATEN LADEN ---
luecken = pd.read_csv(PROCESSED / "analyse_datenluecken.csv", sep=";")
gaps = pd.read_csv(PROCESSED / "analyse_gaps_kreise.csv", sep=";", dtype={"Kennziffer": "string"})
gaps["Kennziffer"] = gaps["Kennziffer"].str.zfill(5)

# NEU: Daten für das Strukturwandel-Balkendiagramm laden
master_final = pd.read_csv(PROCESSED / "inkar_bayern_2023_master_final.csv", sep=";", dtype={"Kennziffer": "string"})
gaps_datei = pd.read_csv(PROCESSED / "analyse_gaps_kreise.csv", sep=";", dtype={"Kennziffer": "string"})
gaps_datei["Kennziffer"] = gaps_datei["Kennziffer"].str.zfill(5) # Auch hier die 0 absichern

geo = gpd.read_file(PROCESSED / "bayern_kreise_2023.geojson")
geo["Kennziffer"] = geo["Kennziffer"].astype(str).str.zfill(5)

# ==========================================
# 1A. BALKENDIAGRAMM (5 Spalten, gleich breit)
# ==========================================
print("Erstelle Balkendiagramm...")
mapping = {
    "Raumstruktur": "Raum", "Bevölkerung und Demografie": "Demografie",
    "Wanderung und Mobilität": "Mobilität", "Bildung und Ausbildung": "Bildung",
    "Geschlechterstruktur": "Geschlecht"
}
luecken_plot = luecken[luecken["dimension"].isin(mapping.keys())].copy()
luecken_plot["kurz"] = luecken_plot["dimension"].map(mapping)
order = ["Raum", "Demografie", "Mobilität", "Bildung", "Geschlecht"]
luecken_plot["kurz"] = pd.Categorical(luecken_plot["kurz"], categories=order, ordered=True)
luecken_plot = luecken_plot.sort_values("kurz")
max_val_bar = luecken_plot["gesamt"].max()

fig1a = go.Figure()
fig1a.add_trace(go.Bar(
    x=luecken_plot["kurz"], y=luecken_plot["gesamt"],
    marker_color=COLOR_PURPLE_LIGHT, text=luecken_plot["gesamt"],
    textposition='outside', textfont=dict(size=22, color=COLOR_TEXT_MAIN, weight="bold"),
    hovertemplate="%{x}: %{y} Indikatoren<extra></extra>", width=0.8
))
fig1a.update_layout(
    paper_bgcolor='rgba(0,0,0,0)', plot_bgcolor='rgba(0,0,0,0)',
    font=dict(family=FONT, color=COLOR_TEXT_GREY),
    height=240, margin=dict(l=0, r=0, t=60, b=0), 
    xaxis=dict(showgrid=False, showline=False, zeroline=False, tickfont=dict(size=14, color=COLOR_TEXT_GREY)),
    yaxis=dict(visible=False, range=[0, max_val_bar * 1.25]), bargap=0.2
)

# ==========================================
# 1B. STACKED BAR
# ==========================================
print("Erstelle Stacked Bar...")
sum_diff = luecken['geschlechterdifferenziert'].sum()
sum_ges = luecken['nur gesamt'].sum()
total = sum_diff + sum_ges
pct_diff = (sum_diff / total) * 100 if total > 0 else 0
pct_ges = (sum_ges / total) * 100 if total > 0 else 0

fig1b = go.Figure()
fig1b.add_trace(go.Bar(y=[''], x=[pct_diff], orientation='h', marker_color=COLOR_PURPLE_DARK, hoverinfo='skip'))
fig1b.add_trace(go.Bar(y=[''], x=[pct_ges], orientation='h', marker_color=COLOR_PURPLE_LIGHT, hoverinfo='skip'))

fig1b.add_annotation(x=pct_diff/2, y=0, text=f"<b>{pct_diff:.0f} %</b>", showarrow=False, font=dict(size=32, color="white"), xanchor='center', yanchor='middle')
fig1b.add_annotation(x=pct_diff + (pct_ges/2), y=0, text=f"<b>{pct_ges:.0f} %</b>", showarrow=False, font=dict(size=32, color=COLOR_TEXT_MAIN), xanchor='center', yanchor='middle')

fig1b.update_layout(
    paper_bgcolor='rgba(0,0,0,0)', plot_bgcolor='rgba(0,0,0,0)',
    font=dict(family=FONT), height=100, margin=dict(l=0, r=0, t=0, b=0),
    barmode='stack', xaxis=dict(visible=False), yaxis=dict(visible=False), showlegend=False, bargap=0
)

# ==========================================
# 2. KARTE (Strukturwandel 2013-2023)
# ==========================================
print("Erstelle Karte...")

# Wir laden deine neu berechnete Tabelle
# WICHTIG: dtype={"Kennziffer": "string"} damit die 0 nicht verloren geht!
strukturwandel = pd.read_csv(
    PROCESSED / "strukturwandel_2013_2023.csv", 
    sep=";", 
    dtype={"Kennziffer": "string"}
)

FOKUS = "Delta_WZ08-BF"  # Die Veränderung des produzierenden Gewerbes
karte = geo.merge(strukturwandel[["Kennziffer", FOKUS]], on="Kennziffer", how="left")

karte_clean = karte.dropna(subset=[FOKUS])
min_row = karte_clean.loc[karte_clean[FOKUS].idxmin()]
max_row = karte_clean.loc[karte_clean[FOKUS].idxmax()]
min_val = min_row[FOKUS]
max_val = max_row[FOKUS]

# Symmetrische Grenze berechnen (z.B. wenn max +5 und min -10, dann Skala -10 bis +10)
max_abs = max(abs(min_val), abs(max_val))
max_abs_int = int(round(max_abs))

# Die 7 Farben für die neue Legende (Rot = Verlust, Blau = Gewinn)
colors_7 = ["#b2182b", "#d6604d", "#f4a582", "#ffffff", "#92c5de", "#4393c3", "#2166ac"]

fig2 = px.choropleth(
    karte, geojson=karte.__geo_interface__, locations="Kennziffer",
    featureidkey="properties.Kennziffer", color=FOKUS,
    color_continuous_scale=[
        (0.0, colors_7[0]), (0.166, colors_7[1]), (0.333, colors_7[2]),
        (0.5, colors_7[3]), 
        (0.666, colors_7[4]), (0.833, colors_7[5]), (1.0, colors_7[6])
    ],
    range_color=[-max_abs, max_abs], # Zwingt die Skala symmetrisch um 0
    hover_name="kreisname",
    labels={FOKUS: "Veränderung Industrie (Pp)"}
)

fig2.update_layout(
    paper_bgcolor='rgba(0,0,0,0)', plot_bgcolor='rgba(0,0,0,0)',
    font=dict(family=FONT, color=COLOR_TEXT_MAIN),
    height=600, margin=dict(l=0, r=0, t=0, b=0),
    showlegend=False,
    coloraxis_showscale=False # <--- DIESE ZEILE HINZUFÜGEN
)

fig2.update_geos(
    fitbounds="locations", visible=False, showframe=False,
    showcoastlines=False, showland=False, showcountries=False,
    bgcolor='rgba(0,0,0,0)'
)
fig2.update_traces(marker_line_color='white', marker_line_width=0.8)

# Karten-Beschriftungen (Stärkster Verlust / Stärkstes Wachstum)
fig2.add_annotation(
    x=11.8, y=48.5, text=f"<b>{min_row['kreisname']}</b><br>({min_val:.1f} Pp)", 
    showarrow=True, arrowhead=2, arrowcolor="#333", ax=-70, ay=40, 
    font=dict(size=12, color="#333"), bgcolor="rgba(255,255,255,0.9)", borderpad=4
)
fig2.add_annotation(
    x=11.0, y=49.5, text=f"<b>{max_row['kreisname']}</b><br>(+{max_val:.1f} Pp)", 
    showarrow=True, arrowhead=2, arrowcolor="#333", ax=60, ay=-40, 
    font=dict(size=12, color="#333"), bgcolor="rgba(255,255,255,0.9)", borderpad=4
)
# Hinweis auf weiße Kreise als Annotation in die Karte setzen
fig2.add_annotation(
    x=11.0, y=47.0, text="<i>Weiße Kreise:<br>Daten von BA geheim gehalten</i>", 
    showarrow=False, 
    font=dict(size=10, color="#666"), bgcolor="rgba(255,255,255,0.7)", borderpad=2
)

# ==========================================
# 3. BALKENDIAGRAMM: GENDER GAP VS. STRUKTURWANDEL
# ==========================================
print("Erstelle Balkendiagramm für Strukturwandel...")

# Daten zusammenführen
df_merge = master_final[["Kennziffer", "strukturwandelregion"]].merge(gaps_datei, on="Kennziffer", how="inner")

# Nur Ja/Nein betrachten (Geheimhaltung rauswerfen)
df_clean = df_merge[df_merge["strukturwandelregion"].isin(["Ja", "Nein"])]

# Mittelwerte berechnen
vergleich = df_clean.groupby("strukturwandelregion")["gap_Fortzugsrate"].mean()

# Werte für das Diagramm
kategorien = ["Stabile Regionen", "Strukturwandelregionen"]
werte = [vergleich.get("Nein", 0), vergleich.get("Ja", 0)]

fig4 = go.Figure()
fig4.add_trace(go.Bar(
    x=kategorien, 
    y=werte,
    marker_color=[COLOR_PURPLE_LIGHT, COLOR_PURPLE_DARK], # Hell für stabil, Dunkel für Wandel
    text=[f"{v:.1f} Pp" for v in werte],
    textposition='outside',
    textfont=dict(size=18, color=COLOR_TEXT_MAIN, weight="bold"),
    width=0.5
))

fig4.update_layout(
    paper_bgcolor='rgba(0,0,0,0)', plot_bgcolor='rgba(0,0,0,0)',
    font=dict(family=FONT, color=COLOR_TEXT_MAIN),
    height=400, margin=dict(l=20, r=20, t=50, b=20),
    xaxis=dict(showgrid=False, showline=True, linecolor="#ccc", tickfont=dict(size=16, weight="bold")),
    yaxis=dict(
        showgrid=True, gridcolor="#e0e0e0", griddash="dot", zeroline=True, 
        zerolinecolor="#1a1a1a", zerolinewidth=1.5, 
        title="Gender-Gap Fortzugsrate (Frauen − Männer)",
        range=[min(werte) - 5, 0] # Skala nach unten erweitern, da Werte negativ sind
    )
)

# ==========================================
# 4. VERTEILUNG (Light Mode Violin)
# ==========================================
print("Erstelle Violin-Plot...")
familien_bildung = ["gap_Schulabgänger mit allgemeiner Hochschulreife", "gap_Schulabgänger mit Hauptschulabschluss"]
plot_df = (
    gaps[["Kennziffer", "lep_gebietskategorie"] + familien_bildung]
    .melt(id_vars=["Kennziffer", "lep_gebietskategorie"], var_name="familie", value_name="gap")
    .dropna(subset=["gap", "lep_gebietskategorie"])
)
plot_df["familie"] = plot_df["familie"].str.replace("gap_Schulabgänger mit ", "", regex=False)
order = ["allgemeiner Hochschulreife", "Hauptschulabschluss"]
plot_df["familie"] = pd.Categorical(plot_df["familie"], categories=[c for c in order if c in plot_df["familie"].unique()], ordered=True)

# Wir übersetzen die Abkürzungen für die Legende
plot_df["lep_gebietskategorie"] = plot_df["lep_gebietskategorie"].replace({
    "VR": "Verdichtungsraum (VR)", 
    "LR": "Ländlicher Raum (LR)"
})

fig3 = px.violin(
    plot_df, x="familie", y="gap", color="lep_gebietskategorie",
    box=True, points="all", 
    color_discrete_map={"Verdichtungsraum (VR)": COLOR_PURPLE_LIGHT, "Ländlicher Raum (LR)": "#e6a0a3"},
    labels={"familie": "", "gap": "Frauen − Männer (Pp)", "lep_gebietskategorie": ""}
)
fig3.update_traces(
    marker=dict(size=5, opacity=0.7, line=dict(width=0)),
    line=dict(width=1, color="#666"), fillcolor="rgba(0,0,0,0)", meanline_visible=False
)
fig3.update_layout(
    paper_bgcolor='rgba(0,0,0,0)', plot_bgcolor='rgba(0,0,0,0)',
    font=dict(family=FONT, color=COLOR_TEXT_MAIN), height=450, margin=dict(l=20, r=20, t=40, b=20),
    legend=dict(orientation="h", yanchor="bottom", y=1.05, xanchor="left", x=0, title=None, font=dict(size=14, color=COLOR_TEXT_GREY)),
    violingap=0.3, violinmode='group'
)
fig3.update_xaxes(showgrid=False, showline=True, linecolor="#ccc", tickfont=dict(size=14, color=COLOR_TEXT_MAIN, weight="bold"))
fig3.update_yaxes(showgrid=True, gridcolor="#e0e0e0", griddash="dot", zeroline=True, zerolinecolor="#1a1a1a", zerolinewidth=1.5, showline=False, tickfont=dict(size=12, color=COLOR_TEXT_GREY))

# ==========================================
# HTML GENERIEREN (Inkl. neuer Custom-Legende)
# ==========================================
OUTPUT_FILE = REPORT_DIR / "scripts" / "preview_v2.html"

# Custom HTML/CSS Legende für die Karte
custom_legend_html = f"""
<div class="custom-legend-container">
    <div class="custom-legend-title">Vorgeschlagene Farbskala</div>
    <div class="custom-legend-bar">
        <div style="background: {colors_7[0]}; border-radius: 4px 0 0 4px;"></div>
        <div style="background: {colors_7[1]};"></div>
        <div style="background: {colors_7[2]};"></div>
        <div style="background: {colors_7[3]};"></div>
        <div style="background: {colors_7[4]};"></div>
        <div style="background: {colors_7[5]};"></div>
        <div style="background: {colors_7[6]}; border-radius: 0 4px 4px 0;"></div>
    </div>
    <div class="custom-legend-labels">
        <span><b>-{max_abs_int}</b></span>
        <span><b>0</b></span>
        <span><b>+{max_abs_int}</b></span>
    </div>
    <div class="custom-legend-subtext">
        <span>Industrie geschrumpft</span>
        <span>Stabil</span>                 
        <span>Industrie gewachsen</span>    
    </div>
    <div class="custom-legend-note">
        Symmetrische Skala basierend auf den Extremwerten der Daten.
    </div>
</div>
"""

html_content = f"""
<!DOCTYPE html>
<html>
<head>
    <meta charset="utf-8">
    <style>
        @import url('https://fonts.googleapis.com/css2?family=Inter:wght@400;600;800&display=swap');
        body {{ 
            font-family: 'Inter', sans-serif; background-color: {COLOR_BG_PAGE}; 
            padding: 20px; display: flex; flex-direction: column; gap: 20px; 
            align-items: center; color: {COLOR_TEXT_MAIN}; margin: 0;
        }}
        .chart-container {{ 
            background: {COLOR_CARD_BG}; padding: 24px 30px; border-radius: 12px; 
            box-shadow: 0 4px 20px rgba(0,0,0,0.05); width: 100%; max-width: 900px; box-sizing: border-box;
        }}
        .main-title {{ margin-top: 0; margin-bottom: 20px; font-weight: 800; font-size: 26px; letter-spacing: -0.5px; }}
        .sub-title {{ margin-top: 0; margin-bottom: 10px; font-weight: 600; color: {COLOR_TEXT_GREY}; font-size: 13px; text-transform: uppercase; letter-spacing: 1px; }}
        .divider {{ height: 1px; background-color: #eaeaea; margin: 15px 0; }}
        .legend-text {{ display: flex; justify-content: space-between; font-size: 13px; color: {COLOR_TEXT_GREY}; margin-top: 8px; margin-bottom: 10px; }}
        .footer-note {{ font-size: 12px; color: #999; margin-top: 10px; }}
        
        /* CSS für die neue Custom-Legende */
        .custom-legend-container {{
            margin-top: 20px;
            background: #f8f9fa; /* Ganz leichter grauer Kasten */
            padding: 20px;
            border-radius: 8px;
            border: 1px solid #eee;
        }}
        .custom-legend-title {{
            font-weight: 600;
            font-size: 14px;
            margin-bottom: 15px;
            color: {COLOR_TEXT_MAIN};
        }}
        .custom-legend-bar {{
            display: flex;
            height: 24px;
            width: 100%;
            border-radius: 4px;
        }}
        .custom-legend-bar div {{
            flex: 1; /* Alle 7 Segmente gleich breit */
        }}
        .custom-legend-labels {{
            display: flex;
            justify-content: space-between;
            font-size: 16px;
            margin-top: 8px;
            color: {COLOR_TEXT_MAIN};
        }}
        .custom-legend-subtext {{
            display: flex;
            justify-content: space-between;
            font-size: 13px;
            color: {COLOR_TEXT_GREY};
            margin-top: 4px;
        }}
        .custom-legend-note {{
            font-size: 12px;
            color: #999;
            margin-top: 12px;
            border-top: 1px solid #eee;
            padding-top: 10px;
        }}
    </style>
</head>
<body>
    <!-- Box 1: Datenverfügbarkeit -->
    <div class="chart-container">
        <div class="main-title">Datenverfügbarkeit im Überblick</div>
        <div class="sub-title">01 · Thematische Verteilung (Anzahl der Indikatoren)</div>
        {fig1a.to_html(full_html=False, include_plotlyjs='cdn')}
        
        <div class="divider"></div>
        
        <div class="sub-title">02 · Geschlechterdifferenzierung</div>
        <div style="font-weight: 600; color: {COLOR_TEXT_MAIN}; font-size: 15px; margin-bottom: 10px;">
            Anteil der Indikatoren mit geschlechtsspezifischen Daten (n=43)
        </div>
        {fig1b.to_html(full_html=False, include_plotlyjs=False)}
        
        <div class="legend-text">
            <span><span style="color: {COLOR_PURPLE_DARK}; font-size:16px;">■</span> Geschlechterdifferenziert (Frauen & Männer getrennt)</span>
            <span><span style="color: {COLOR_PURPLE_LIGHT}; font-size:16px;">■</span> Nur Gesamtwerte (keine Trennung)</span>
        </div>
        
        <div class="footer-note">
            <b>Hinweis:</b> "Geschlechterdifferenziert" bedeutet, dass der Indikator entweder getrennte Werte für Frauen und Männer oder einen Frauenanteil ausweist. 
            Bei den übrigen 49 % der Indikatoren (z.B. Einwohnerdichte oder Bodenfläche) liegen nur Gesamtwerte vor.
        </div>
    </div>
    
        <!-- Box 2: Karte mit Custom-Legende -->
    <div class="chart-container">
        <div class="main-title">Strukturwandel der Industrie</div>
        <div class="sub-title" style="margin-top: -15px; text-transform: none;">Veränderung des Anteils des produzierenden Gewerbes (2013–2023) in Prozentpunkten</div>
        {fig2.to_html(full_html=False, include_plotlyjs=False)}
        
        {custom_legend_html}
    </div>
    
        <!-- Box 3: Balkendiagramm (NEU) -->
    <div class="chart-container">
        <div class="main-title">Strukturwandel verstärkt Gender-Gap</div>
        <div class="sub-title" style="margin-top: -15px; text-transform: none;">Durchschnittlicher Gender-Gap bei der Fortzugsrate nach Regionstyp</div>
        {fig4.to_html(full_html=False, include_plotlyjs=False)}
        <div class="footer-note">
            Ein negativer Wert bedeutet, dass die Fortzugsrate der Männer höher ist als die der Frauen. 
            In Regionen mit starkem industriellen Wandel ist diese Lücke deutlich größer.
        </div>
    </div>

    <!-- Box 4: Violin Plot -->
    <div class="chart-container">
        <div class="main-title">Bildungs-Gaps nach Raumtyp</div>
        <div class="sub-title" style="margin-top: -15px; text-transform: none;">Verteilung der Differenz (Frauen − Männer) nach Abschlussart</div>
        {fig3.to_html(full_html=False, include_plotlyjs=False)}
    </div>
</body>
</html>
"""

try:
    with open(OUTPUT_FILE, "w", encoding="utf-8") as f:
        f.write(html_content)
    print("\n✅ Fertig! Die Datei wurde erfolgreich erstellt.")
    print("Du kannst sie jetzt mit diesem Befehl öffnen:")
    print(f"open \"{OUTPUT_FILE}\"")
except Exception as e:
    print(f"❌ Fehler beim Schreiben der HTML-Datei: {e}")