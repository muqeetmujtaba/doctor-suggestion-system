import streamlit as st
import pandas as pd


# -----------------------------
# Page Configuration
# -----------------------------

st.set_page_config(
    page_title="Doctor Recommendation System",
    page_icon="🩺",
    layout="wide"
)


# -----------------------------
# Load Dataset
# -----------------------------

@st.cache_data
def load_data():
    df = pd.read_csv("doctors.csv")

    # Clean specialty
    df["speciality"] = (
        df["speciality"]
        .astype(str)
        .str.strip()
    )

    # Combine similar specialties
    df["speciality"] = df["speciality"].replace({
        "Paediatric": "Pediatrician",
        "Child Specialist": "Pediatrician",
        "Pediatricians": "Pediatrician"
    })

    # Clean location
    df["location"] = (
        df["location"]
        .astype(str)
        .str.strip()
    )

    df["location"] = df["location"].replace(
        ["nan", "", "None"],
        pd.NA
    )

    df["location"] = df["location"].fillna("Unknown")

    # Clean fee
    df["fee_numeric"] = (
        df["fee"]
        .astype(str)
        .str.replace(r"[^\d.]", "", regex=True)
    )

    df["fee_numeric"] = pd.to_numeric(
        df["fee_numeric"],
        errors="coerce"
    )

    return df


df = load_data()


# -----------------------------
# Recommendation Function
# -----------------------------

def find_doctors(
    specialty,
    location=None,
    max_fee=None,
    top_n=5
):

    results = df.copy()

    results["score"] = 0

    # Specialty match
    specialty_match = (
        results["speciality"]
        .str.contains(
            specialty,
            case=False,
            na=False
        )
    )

    results.loc[
        specialty_match,
        "score"
    ] += 50

    # Location match
    if location and location != "All":

        location_match = (
            results["location"]
            .str.contains(
                location,
                case=False,
                na=False
            )
        )

        results.loc[
            location_match,
            "score"
        ] += 30

    # Fee match
    if max_fee is not None:

        fee_match = (
            results["fee_numeric"].notna()
            & (results["fee_numeric"] <= max_fee)
        )

        results.loc[
            fee_match,
            "score"
        ] += 20

    # Only specialty matches
    results = results[
        specialty_match
    ]

    # Sort
    results = results.sort_values(
        by=["score", "fee_numeric"],
        ascending=[False, True],
        na_position="last"
    )

    return results.head(top_n)


# -----------------------------
# Title
# -----------------------------

st.title("🩺 Doctor Recommendation System")

st.write(
    "Find doctors based on specialty, location and consultation fee."
)

st.divider()


# -----------------------------
# Sidebar
# -----------------------------

st.sidebar.header("🔎 Search Filters")


specialties = sorted(
    df["speciality"]
    .dropna()
    .unique()
)

locations = sorted(
    df["location"]
    .dropna()
    .unique()
)


selected_specialty = st.sidebar.selectbox(
    "Medical Specialty",
    specialties
)


selected_location = st.sidebar.selectbox(
    "Location",
    ["All"] + locations
)


max_fee = st.sidebar.number_input(
    "Maximum Fee (Rs.)",
    min_value=0,
    value=3000,
    step=500
)


top_n = st.sidebar.slider(
    "Number of Doctors",
    min_value=1,
    max_value=10,
    value=5
)


# -----------------------------
# Search Button
# -----------------------------

if st.sidebar.button("🔍 Find Doctors"):

    results = find_doctors(
        specialty=selected_specialty,
        location=selected_location,
        max_fee=max_fee,
        top_n=top_n
    )

    if len(results) == 0:

        st.warning(
            "No matching doctors found."
        )

    else:

        st.success(
            f"{len(results)} doctors found!"
        )

        for _, doctor in results.iterrows():

            st.subheader(
                f"👨‍⚕️ {doctor['name']}"
            )

            col1, col2, col3 = st.columns(3)

            with col1:
                st.write(
                    f"**Specialty:** {doctor['speciality']}"
                )

            with col2:
                st.write(
                    f"**Location:** {doctor['location']}"
                )

            with col3:

                if pd.notna(doctor["fee_numeric"]):
                    st.write(
                        f"**Fee:** Rs. {doctor['fee_numeric']:,.0f}"
                    )
                else:
                    st.write(
                        "**Fee:** Not available"
                    )

            if pd.notna(doctor["designation"]):
                st.write(
                    f"**Designation:** {doctor['designation']}"
                )

            st.write(
                f"⭐ Recommendation Score: "
                f"{doctor['score']}/100"
            )

            st.divider()


# -----------------------------
# Disclaimer
# -----------------------------

st.caption(
    "⚠️ This system provides doctor recommendations "
    "based on available dataset information. "
    "It does not provide medical diagnosis or treatment advice."
)