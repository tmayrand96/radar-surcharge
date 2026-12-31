from __future__ import annotations

import csv
import io
import json
from decimal import Decimal
from typing import Any

import pandas as pd
import streamlit as st

from app.radar import DeadlineItem, compute_weekly_radar

STATUS_COLORS: dict[str, str] = {
    "OK": "#10B981",
    "Tendu": "#F59E0B",
    "Surcharge": "#EF4444",
}


def _style_status(value: Any) -> str:
    """Colorize status labels using the DevOps semantic palette."""
    color = STATUS_COLORS.get(str(value))
    if not color:
        return ""
    return f"color: {color}; font-weight: 600;"


def _row_to_deadline(row: dict[str, Any]) -> DeadlineItem:
    """Convert a data_editor row (or JSON dict) to DeadlineItem, supporting FR/EN keys."""
    title = str(row.get("titre") if row.get("titre") is not None else row.get("title", "")).strip()
    due_week_raw = (
        row.get("semaine_echeance")
        if row.get("semaine_echeance") is not None
        else row.get("due_week", 1)
    )
    effort_raw = (
        row.get("heures_effort")
        if row.get("heures_effort") is not None
        else row.get("effort_hours", "0")
    )
    spread_raw = (
        row.get("semaines_etalement")
        if row.get("semaines_etalement") is not None
        else row.get("spread_weeks", 2)
    )
    return DeadlineItem(
        title=title,
        due_week=int(due_week_raw),
        effort_hours=Decimal(str(effort_raw)),
        spread_weeks=int(spread_raw),
    )


def _parse_deadlines(rows: list[dict[str, Any]]) -> list[DeadlineItem]:
    """Parse a list of deadline dicts (from data_editor or JSON)."""
    if not isinstance(rows, list):
        msg = "Les échéances doivent être une liste."
        raise TypeError(msg)
    return [_row_to_deadline(row) for row in rows]


def _validate_deadlines(deadlines: list[DeadlineItem], horizon: int) -> list[str]:
    """Validate deadlines and return list of error messages."""
    errors = []
    for i, item in enumerate(deadlines):
        if item.due_week < 1 or item.due_week > horizon:
            errors.append(
                f"Échéance {i + 1} ({item.title}): "
                f"semaine_echeance={item.due_week} doit être entre 1 et {horizon}"
            )
        if item.effort_hours < 0:
            errors.append(
                f"Échéance {i + 1} ({item.title}): "
                f"heures_effort doit être ≥ 0 (valeur: {item.effort_hours})"
            )
        if item.spread_weeks < 1:
            errors.append(
                f"Échéance {i + 1} ({item.title}): "
                f"semaines_etalement doit être ≥ 1 (valeur: {item.spread_weeks})"
            )
    return errors


def _default_deadlines_df() -> list[dict[str, Any]]:
    """Return default deadlines as list of dicts for data_editor."""
    return [
        {"titre": "TP 1", "semaine_echeance": 1, "heures_effort": 6.0, "semaines_etalement": 1},
        {"titre": "Examen", "semaine_echeance": 2, "heures_effort": 21.0, "semaines_etalement": 1},
        {"titre": "Projet", "semaine_echeance": 3, "heures_effort": 13.0, "semaines_etalement": 1},
    ]


def _export_to_csv(reports: list[Any]) -> str:
    """Export reports to CSV format."""
    output = io.StringIO()
    writer = csv.DictWriter(
        output, fieldnames=["Semaine", "Charge (h)", "Capacité (h)", "Écart (h)", "Statut"]
    )
    writer.writeheader()
    for r in reports:
        writer.writerow(
            {
                "Semaine": f"Semaine {r.week}",
                "Charge (h)": float(r.load_hours),
                "Capacité (h)": float(r.capacity_hours),
                "Écart (h)": float(r.delta_hours),
                "Statut": r.status,
            }
        )
    return output.getvalue()


def _export_to_json(deadlines: list[DeadlineItem]) -> str:
    """Export deadlines to JSON (FR keys)."""
    data = [
        {
            "titre": item.title,
            "semaine_echeance": item.due_week,
            "heures_effort": float(item.effort_hours),
            "semaines_etalement": item.spread_weeks,
        }
        for item in deadlines
    ]
    return json.dumps(data, ensure_ascii=False, indent=2)


def main() -> None:
    st.set_page_config(page_title="radar-surcharge MVP", layout="wide")
    st.title("radar-surcharge — Radar temporel (MVP)")
    st.caption("Capacité · Étalement · Détection de surcharge")

    # ========== Paramètres Section ==========
    with st.expander("⚙️ Paramètres", expanded=True):
        col1, col2 = st.columns(2)
        with col1:
            capacity = Decimal(
                str(
                    st.number_input(
                        "Capacité hebdomadaire (h)", min_value=1.0, value=14.0, step=0.5
                    )
                )
            )
        with col2:
            horizon = int(
                st.slider("Durée du trimestre (semaines)", min_value=1, max_value=15, value=3)
            )

        st.subheader("Édition des échéances")

        # Initialize session state for deadlines if needed
        if "deadlines_data" not in st.session_state:
            st.session_state.deadlines_data = _default_deadlines_df()

        # Data editor for deadlines
        edited_data = st.data_editor(
            st.session_state.deadlines_data,
            use_container_width=True,
            key="deadlines_editor",
            column_config={
                "titre": st.column_config.TextColumn("Titre", width="medium"),
                "semaine_echeance": st.column_config.NumberColumn(
                    "Semaine échéance", min_value=1, max_value=horizon, step=1
                ),
                "heures_effort": st.column_config.NumberColumn(
                    "Heures effort", min_value=0.0, step=0.5
                ),
                "semaines_etalement": st.column_config.NumberColumn(
                    "Semaines étalement", min_value=1, step=1
                ),
            },
        )
        st.session_state.deadlines_data = edited_data

        # Import/Export JSON (repliable)
        with st.expander("📋 Import/Export JSON"):
            col_imp, col_exp = st.columns(2)
            with col_imp:
                st.write("**Importer depuis JSON**")
                json_import = st.text_area(
                    "Collez un JSON ici (clés FR ou EN)",
                    height=120,
                    key="json_import_area",
                )
                if st.button("Charger JSON"):
                    try:
                        rows = json.loads(json_import)
                        if isinstance(rows, list):
                            st.session_state.deadlines_data = rows
                            st.success("JSON importé avec succès")
                            st.rerun()
                    except json.JSONDecodeError as e:
                        st.error(f"JSON invalide : {e}")

            with col_exp:
                st.write("**Exporter en JSON**")
                try:
                    temp_deadlines = _parse_deadlines(st.session_state.deadlines_data)
                    json_export = _export_to_json(temp_deadlines)
                    st.code(json_export, language="json")
                    st.download_button(
                        "Télécharger JSON", json_export, "deadlines.json", "application/json"
                    )
                except (ValueError, json.JSONDecodeError) as e:
                    st.error(f"Impossible de générer l'export : {e}")

    # ========== Calcul et Résultats ==========
    if st.button("📊 Calculer le radar", key="calculate_btn"):
        try:
            # Parse and validate deadlines
            deadlines = _parse_deadlines(st.session_state.deadlines_data)
            validation_errors = _validate_deadlines(deadlines, horizon)

            if validation_errors:
                st.error("❌ Erreurs de validation :")
                for err in validation_errors:
                    st.error(f"  • {err}")
                st.stop()

            # Compute radar
            reports = compute_weekly_radar(capacity, deadlines, horizon_weeks=horizon)
            st.session_state.last_reports = reports

        except (ValueError, json.JSONDecodeError) as exc:
            st.error(f"❌ Erreur lors du calcul : {exc}")
            st.stop()

    # Display results if available
    if "last_reports" in st.session_state:
        reports = st.session_state.last_reports

        # ========== KPI Cards ==========
        st.subheader("📈 Résumé KPI")
        col1, col2, col3, col4 = st.columns(4)

        status_counts = {"OK": 0, "Tendu": 0, "Surcharge": 0}
        max_delta = Decimal(0)
        for r in reports:
            status_counts[r.status] += 1
            if abs(r.delta_hours) > abs(max_delta):
                max_delta = r.delta_hours

        with col1:
            st.metric("✅ Semaines OK", status_counts["OK"])
        with col2:
            st.metric("⚠️ Semaines Tendu", status_counts["Tendu"])
        with col3:
            st.metric("🔴 Semaines Surcharge", status_counts["Surcharge"])
        with col4:
            st.metric("📊 Pire écart (h)", f"{max_delta:+.2f}")

        # ========== Résultats en tableau ==========
        st.subheader("📋 Détail par semaine")

        # Quick filter
        filter_status = st.radio(
            "Filtrer par statut :",
            options=["Tous", "Tendu", "Surcharge"],
            horizontal=True,
            key="filter_status",
        )

        filtered_reports = reports
        if filter_status == "Tendu":
            filtered_reports = [r for r in reports if r.status == "Tendu"]
        elif filter_status == "Surcharge":
            filtered_reports = [r for r in reports if r.status == "Surcharge"]

        df_display = pd.DataFrame(
            [
                {
                    "Semaine": f"Semaine {r.week}",
                    "Charge (h)": float(r.load_hours),
                    "Capacité (h)": float(r.capacity_hours),
                    "Écart (h)": float(r.delta_hours),
                    "Statut": r.status,
                }
                for r in filtered_reports
            ]
        )
        styled_df = df_display.style.map(_style_status, subset=["Statut"])
        st.dataframe(styled_df, use_container_width=True)

        # ========== Graphique Charge vs Capacité ==========
        st.subheader("📉 Charge vs Capacité")

        chart_data = pd.DataFrame(
            {
                "Semaine": [f"S{r.week}" for r in reports],
                "Charge": [float(r.load_hours) for r in reports],
                "Capacité": [float(r.capacity_hours) for r in reports],
            }
        )
        st.line_chart(chart_data, x="Semaine", use_container_width=True)

        # ========== Exports ==========
        st.subheader("💾 Téléchargements")
        col_csv, col_json = st.columns(2)

        with col_csv:
            csv_data = _export_to_csv(reports)
            st.download_button("📥 Télécharger CSV", csv_data, "rapport.csv", "text/csv")

        with col_json:
            json_reports = json.dumps(
                [
                    {
                        "semaine": r.week,
                        "charge_h": float(r.load_hours),
                        "capacite_h": float(r.capacity_hours),
                        "ecart_h": float(r.delta_hours),
                        "statut": r.status,
                    }
                    for r in reports
                ],
                ensure_ascii=False,
                indent=2,
            )
            st.download_button(
                "📥 Télécharger Rapport JSON", json_reports, "rapport.json", "application/json"
            )


if __name__ == "__main__":
    main()
