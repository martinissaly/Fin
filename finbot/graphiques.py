"""Graphiques Plotly réutilisés par les pages Streamlit.

Règles suivies : une seule échelle verticale par graphique (pas de double axe),
couleurs attribuées dans un ordre fixe, traits fins, survol activé partout.
"""

from __future__ import annotations

import pandas as pd
import plotly.graph_objects as go

# Palette catégorielle (ordre fixe, testée pour les daltonismes courants)
SERIES = ["#2a78d6", "#eb6834", "#1baf7a", "#eda100", "#e87ba4", "#008300", "#6250d6", "#e34948"]
# Couleurs d'état, réservées aux constats (jamais utilisées pour une série)
ETAT = {"point_fort": "#0ca30c", "vigilance": "#fab219", "alerte": "#d03b3b"}
ICONES = {"point_fort": "✅", "vigilance": "⚠️", "alerte": "🚨"}


def _mise_en_page(fig: go.Figure, titre: str, format_y: str | None = None, hauteur: int = 360) -> go.Figure:
    fig.update_layout(
        title=dict(text=titre, x=0, font=dict(size=16)),
        height=hauteur,
        margin=dict(l=10, r=10, t=50, b=10),
        legend=dict(orientation="h", yanchor="top", y=-0.12, xanchor="left", x=0),
        hovermode="x unified",
        bargap=0.35,
        bargroupgap=0.08,
    )
    fig.update_xaxes(showgrid=False, type="category")
    fig.update_yaxes(gridcolor="rgba(128,128,128,0.15)", zeroline=True, zerolinecolor="rgba(128,128,128,0.4)")
    if format_y:
        fig.update_yaxes(tickformat=format_y)
    return fig


def barres(donnees: dict[str, pd.Series], titre: str, unite: str = "M") -> go.Figure:
    fig = go.Figure()
    for i, (nom, s) in enumerate(donnees.items()):
        fig.add_bar(x=[str(a) for a in s.index], y=s.values, name=nom,
                    marker=dict(color=SERIES[i], cornerradius=4),
                    hovertemplate=f"%{{y:,.0f}} {unite}<extra>{nom}</extra>")
    fig = _mise_en_page(fig, titre)
    fig.update_layout(showlegend=len(donnees) > 1)
    return fig


def lignes(donnees: dict[str, pd.Series], titre: str, format_y: str | None = None,
           seuils: dict[str, float] | None = None, suffixe: str = "") -> go.Figure:
    fig = go.Figure()
    fmt = ".1%" if format_y == ".0%" else ".2f"
    for i, (nom, s) in enumerate(donnees.items()):
        s = s.dropna()
        fig.add_scatter(x=[str(a) for a in s.index], y=s.values, name=nom, mode="lines+markers",
                        line=dict(color=SERIES[i], width=2), marker=dict(size=8),
                        hovertemplate=f"%{{y:{fmt}}}{suffixe}<extra>{nom}</extra>")
    for libelle, valeur in (seuils or {}).items():
        fig.add_hline(y=valeur, line=dict(color="rgba(128,128,128,0.6)", width=1, dash="dot"),
                      annotation_text=libelle, annotation_position="top left")
    fig = _mise_en_page(fig, titre, format_y)
    fig.update_layout(showlegend=len(donnees) > 1)
    return fig


def radar(scores: dict[str, int], titre: str = "Profil financier (score sur 100)") -> go.Figure:
    cats = list(scores) + [list(scores)[0]]
    vals = list(scores.values()) + [list(scores.values())[0]]
    fig = go.Figure(go.Scatterpolar(r=vals, theta=cats, fill="toself", name="Score",
                                    line=dict(color=SERIES[0], width=2),
                                    fillcolor="rgba(42,120,214,0.2)",
                                    hovertemplate="%{theta} : %{r}/100<extra></extra>"))
    fig.update_layout(title=dict(text=titre, x=0, font=dict(size=16)), height=380,
                      margin=dict(l=80, r=80, t=60, b=30), showlegend=False,
                      polar=dict(radialaxis=dict(range=[0, 100], tickvals=[25, 50, 75], showline=False)))
    return fig


def performance_cumulee(series: dict[str, pd.Series], titre: str = "Performance cumulée (base 100)") -> go.Figure:
    fig = go.Figure()
    for i, (nom, r) in enumerate(series.items()):
        v = 100 * (1 + r).cumprod()
        fig.add_scatter(x=v.index, y=v.values, name=nom, mode="lines", line=dict(color=SERIES[i], width=2),
                        hovertemplate=f"%{{y:.1f}}<extra>{nom}</extra>")
    fig = _mise_en_page(fig, titre, hauteur=400)
    fig.update_xaxes(type="date")
    return fig


def courbe_drawdown(dd: pd.Series, titre: str = "Baisse depuis le plus haut (drawdown)") -> go.Figure:
    fig = go.Figure(go.Scatter(x=dd.index, y=dd.values, mode="lines", fill="tozeroy", name="Drawdown",
                               line=dict(color=SERIES[0], width=2), fillcolor="rgba(42,120,214,0.15)",
                               hovertemplate="%{y:.1%}<extra></extra>"))
    fig = _mise_en_page(fig, titre, ".0%", hauteur=300)
    fig.update_xaxes(type="date")
    fig.update_layout(showlegend=False)
    return fig


def heatmap_correlation(corr: pd.DataFrame, titre: str = "Corrélations entre actifs") -> go.Figure:
    # Échelle divergente bleu <-> rouge avec milieu neutre gris
    echelle = [[0, "#1c5cab"], [0.5, "#f0efec"], [1, "#c23a3a"]]
    fig = go.Figure(go.Heatmap(z=corr.values, x=corr.columns, y=corr.index, zmin=-1, zmax=1,
                               colorscale=echelle, xgap=2, ygap=2,
                               text=corr.round(2).values, texttemplate="%{text}",
                               hovertemplate="%{y} / %{x} : %{z:.2f}<extra></extra>"))
    fig.update_layout(title=dict(text=titre, x=0, font=dict(size=16)), height=420,
                      margin=dict(l=10, r=10, t=50, b=10))
    fig.update_yaxes(autorange="reversed")
    return fig


def poids_vs_risque(poids: pd.Series, contrib: pd.Series, poids_opt: pd.Series | None = None) -> go.Figure:
    fig = go.Figure()
    fig.add_bar(x=poids.index, y=poids.values, name="Poids actuel", marker=dict(color=SERIES[0], cornerradius=4),
                hovertemplate="%{y:.1%}<extra>Poids actuel</extra>")
    fig.add_bar(x=contrib.index, y=contrib.values, name="Part du risque", marker=dict(color=SERIES[1], cornerradius=4),
                hovertemplate="%{y:.1%}<extra>Part du risque</extra>")
    if poids_opt is not None:
        fig.add_bar(x=poids_opt.index, y=poids_opt.values, name="Poids optimisé",
                    marker=dict(color=SERIES[2], cornerradius=4),
                    hovertemplate="%{y:.1%}<extra>Poids optimisé</extra>")
    return _mise_en_page(fig, "Poids, contribution au risque et allocation optimisée", ".0%", hauteur=380)


def frontiere(front: pd.DataFrame, points: dict[str, tuple[float, float]], actifs: pd.DataFrame) -> go.Figure:
    fig = go.Figure()
    fig.add_scatter(x=front["volatilite"], y=front["rendement"], mode="lines", name="Frontière efficiente",
                    line=dict(color=SERIES[0], width=2),
                    hovertemplate="Vol. %{x:.1%} · Rend. %{y:.1%}<extra>Frontière</extra>")
    fig.add_scatter(x=actifs["volatilite"], y=actifs["rendement"], mode="markers+text", name="Actifs seuls",
                    text=actifs.index, textposition="top center", textfont=dict(size=11),
                    marker=dict(color="rgba(128,128,128,0.7)", size=8),
                    hovertemplate="%{text}<br>Vol. %{x:.1%} · Rend. %{y:.1%}<extra></extra>")
    for i, (nom, (vol, rend)) in enumerate(points.items(), start=1):
        fig.add_scatter(x=[vol], y=[rend], mode="markers", name=nom,
                        marker=dict(color=SERIES[i], size=13, symbol=["circle", "diamond", "square"][i - 1],
                                    line=dict(color="white", width=2)),
                        hovertemplate=f"{nom}<br>Vol. %{{x:.1%}} · Rend. %{{y:.1%}}<extra></extra>")
    fig = _mise_en_page(fig, "Rendement espéré et risque (frontière de Markowitz)", ".0%", hauteur=440)
    fig.update_xaxes(type="linear", tickformat=".0%", title="Volatilité annuelle", showgrid=True,
                     gridcolor="rgba(128,128,128,0.15)")
    fig.update_yaxes(title="Rendement annuel moyen")
    fig.update_layout(hovermode="closest", margin=dict(l=10, r=10, t=50, b=120),
                      legend=dict(orientation="h", yanchor="top", y=-0.3, xanchor="left", x=0))
    return fig
