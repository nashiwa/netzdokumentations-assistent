import json
from time import perf_counter

import psycopg
import streamlit as st
from openai import OpenAIError

from src.answer import generate_answer
from src.database import load_assets, load_current_chunks
from src.retrieve import build_evidence, search_chunks


st.title("Netzdokumentations-Assistent")

# Load stations from PostgreSQL.
try:
    assets = load_assets()
except psycopg.Error:
    st.error("Die Datenbankverbindung ist fehlgeschlagen.")
    st.stop()

if not assets:
    st.info("Keine Stationen in der Datenbank vorhanden.")
    st.stop()

asset_ids = [asset["asset_id"] for asset in assets]
selected_asset_id = st.selectbox("Station auswählen", asset_ids)

markers = [
    {
        "lat": asset["latitude"],
        "lon": asset["longitude"],
        "color": "#F97316"
        if asset["asset_id"] == selected_asset_id
        else "#3B82F6",
    }
    for asset in assets
]

map_html = """
<link rel="stylesheet"
      href="https://cdn.jsdelivr.net/npm/leaflet@1.9.4/dist/leaflet.css">
<div id="map" style="height: 350px;"></div>
<script src="https://cdn.jsdelivr.net/npm/leaflet@1.9.4/dist/leaflet.js"></script>
<script>
    const markers = __MARKERS__;
    const map = L.map("map");
    const points = markers.map(marker => [marker.lat, marker.lon]);

    map.fitBounds(points, {padding: [25, 25], maxZoom: 13});

    L.tileLayer("https://tile.openstreetmap.org/{z}/{x}/{y}.png", {
        attribution: '© <a href="https://www.openstreetmap.org/copyright">OpenStreetMap</a> contributors'
    }).addTo(map);

    for (const marker of markers) {
        L.circleMarker([marker.lat, marker.lon], {
            radius: 7,
            color: marker.color,
            fillOpacity: 0.9
        }).addTo(map);
    }
</script>
"""

st.subheader("Karte der Demostationen")
st.iframe(
    map_html.replace("__MARKERS__", json.dumps(markers)),
    height=370,
)

with st.form("question_form"):
    question = st.text_input("Frage eingeben")
    submitted = st.form_submit_button("Frage stellen")

if submitted:
    question = question.strip()

    if not question:
        st.warning("Bitte gib eine Frage ein.")
        st.stop()

    search_start = perf_counter()

    try:
        current_chunks = load_current_chunks(selected_asset_id)
    except psycopg.Error:
        st.error("Die Dokumentabschnitte konnten nicht geladen werden.")
        st.stop()
    except ValueError as error:
        st.error(str(error))
        st.stop()

    if not current_chunks:
        st.info("Für diese Station sind keine aktuellen Dokumentabschnitte vorhanden.")
        st.stop()

    top_chunks = search_chunks(
        question, selected_asset_id, current_chunks
    )
    search_seconds = perf_counter() - search_start

    if not top_chunks:
        st.info("Keine passenden Dokumentabschnitte gefunden.")
        st.stop()

    evidence, allowed_citations = build_evidence(top_chunks)

    try:
        with st.spinner("Antwort wird erstellt …"):
            answer_start = perf_counter()
            answer = generate_answer(
                question,
                selected_asset_id,
                evidence,
                allowed_citations,
            )
            answer_seconds = perf_counter() - answer_start

    except OpenAIError:
        st.error(
            "Die Antwort konnte nicht erstellt werden. "
            "Die gefundenen Quellen werden unten angezeigt."
        )
    except ValueError as error:
        st.error(str(error))
    else:
        st.subheader("Antwort")
        st.write(answer)
        st.caption(
            f"Suche: {search_seconds:.3f} s · "
            f"Antwort: {answer_seconds:.2f} s"
        )

    st.subheader("Gefundene Quellen")

    for score, chunk in top_chunks:
        label = (
            f"{chunk['document_id']} · {chunk['title']} · "
            f"Seite {chunk['page_number']}"
        )

        with st.expander(label):
            st.caption(
                f"Version {chunk['version']} · Score {score}"
            )
            st.text(chunk["text"])