import streamlit as st
import pandas as pd


# =========================================================
# PAGE CONFIGURATION
# =========================================================

st.set_page_config(
    page_title="Smart Doctor Recommendation",
    page_icon="🩺",
    layout="wide"
)


# =========================================================
# CUSTOM CSS
# =========================================================

st.markdown("""
<style>

.main-title {
    font-size: 42px;
    font-weight: 700;
    text-align: center;
    margin-bottom: 5px;
}

.subtitle {
    text-align: center;
    font-size: 18px;
    margin-bottom: 30px;
}

.doctor-card {
    padding: 20px;
    border-radius: 15px;
    border: 1px solid rgba(128,128,128,0.3);
    margin-bottom: 15px;
}

.score {
    font-size: 22px;
    font-weight: bold;
}

</style>
""", unsafe_allow_html=True)


# =========================================================
# LOAD DATA
# =========================================================

@st.cache_data
def load_data():

    df = pd.read_csv("doctors.csv")

    # -------------------------
    # Clean column names
    # -------------------------

    df.columns = (
        df.columns
        .str.strip()
        .str.lower()
    )

    # -------------------------
    # Specialty cleaning
    # -------------------------

    df["speciality"] = (
        df["speciality"]
        .astype(str)
        .str.strip()
    )

    df["speciality"] = df["speciality"].replace({

        "Paediatric": "Pediatrician",

        "Child Specialist": "Pediatrician",

        "Pediatricians": "Pediatrician"

    })

    # -------------------------
    # Location cleaning
    # -------------------------

    df["location"] = (
        df["location"]
        .astype(str)
        .str.strip()
    )

    df["location"] = df["location"].replace(
        ["nan", "", "None"],
        pd.NA
    )

    df["location"] = df["location"].fillna(
        "Unknown"
    )

    # -------------------------
    # Fee cleaning
    # -------------------------

    df["fee_numeric"] = (
        df["fee"]
        .astype(str)
        .str.replace(
            r"[^\d.]",
            "",
            regex=True
        )
    )

    df["fee_numeric"] = pd.to_numeric(
        df["fee_numeric"],
        errors="coerce"
    )

    return df


df = load_data()


# =========================================================
# HEADER
# =========================================================

st.markdown(
    '<div class="main-title">🩺 Smart Doctor Recommendation System</div>',
    unsafe_allow_html=True
)

st.markdown(
    '<div class="subtitle">'
    'Find suitable doctors using specialty, location and consultation budget.'
    '</div>',
    unsafe_allow_html=True
)


# =========================================================
# DASHBOARD METRICS
# =========================================================

total_doctors = len(df)

total_specialties = df["speciality"].nunique()

total_locations = df["location"].nunique()

average_fee = df["fee_numeric"].mean()


col1, col2, col3, col4 = st.columns(4)


with col1:
    st.metric(
        "👨‍⚕️ Total Doctors",
        f"{total_doctors:,}"
    )


with col2:
    st.metric(
        "🩺 Specialties",
        f"{total_specialties:,}"
    )


with col3:
    st.metric(
        "📍 Locations",
        f"{total_locations:,}"
    )


with col4:

    if pd.notna(average_fee):

        st.metric(
            "💰 Average Fee",
            f"Rs. {average_fee:,.0f}"
        )

    else:

        st.metric(
            "💰 Average Fee",
            "N/A"
        )


st.divider()


# =========================================================
# SIDEBAR FILTERS
# =========================================================

st.sidebar.title("🔎 Doctor Search")

st.sidebar.write(
    "Use the filters below to find doctors."
)


# Doctor name search

doctor_search = st.sidebar.text_input(
    "👨‍⚕️ Doctor Name",
    placeholder="Enter doctor name..."
)


# Specialty

specialties = sorted(
    df["speciality"]
    .dropna()
    .unique()
)


selected_specialty = st.sidebar.selectbox(
    "🩺 Medical Specialty",
    ["All"] + specialties
)


# Location

locations = sorted(
    df["location"]
    .dropna()
    .unique()
)


selected_location = st.sidebar.selectbox(
    "📍 Location",
    ["All"] + locations
)


# Fee

available_fees = df["fee_numeric"].dropna()


if len(available_fees) > 0:

    maximum_dataset_fee = int(
        available_fees.max()
    )

else:

    maximum_dataset_fee = 10000


max_fee = st.sidebar.slider(
    "💰 Maximum Consultation Fee",
    min_value=0,
    max_value=maximum_dataset_fee,
    value=min(
        3000,
        maximum_dataset_fee
    ),
    step=100
)


# Number of doctors

top_n = st.sidebar.slider(
    "👨‍⚕️ Number of Results",
    min_value=1,
    max_value=10,
    value=5
)


# =========================================================
# RECOMMENDATION FUNCTION
# =========================================================

def recommend_doctors(
    specialty,
    location,
    doctor_name,
    max_fee,
    top_n
):

    results = df.copy()

    results["score"] = 0

    # ----------------------------------
    # Specialty Score
    # ----------------------------------

    if specialty != "All":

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

    else:

        specialty_match = pd.Series(
            True,
            index=results.index
        )


    # ----------------------------------
    # Location Score
    # ----------------------------------

    if location != "All":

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

    else:

        location_match = pd.Series(
            True,
            index=results.index
        )


    # ----------------------------------
    # Doctor Name Search
    # ----------------------------------

    if doctor_name.strip() != "":

        name_match = (
            results["name"]
            .astype(str)
            .str.contains(
                doctor_name,
                case=False,
                na=False
            )
        )

        results = results[name_match]


    # ----------------------------------
    # Fee Score
    # ----------------------------------

    fee_match = (
        results["fee_numeric"].notna()
        &
        (
            results["fee_numeric"]
            <= max_fee
        )
    )

    results.loc[
        fee_match,
        "score"
    ] += 20


    # ----------------------------------
    # Filter Specialty
    # ----------------------------------

    if specialty != "All":

        results = results[
            results["speciality"]
            .str.contains(
                specialty,
                case=False,
                na=False
            )
        ]


    # ----------------------------------
    # Sorting
    # ----------------------------------

    results = results.sort_values(
        by=[
            "score",
            "fee_numeric"
        ],
        ascending=[
            False,
            True
        ],
        na_position="last"
    )


    return results.head(top_n)


# =========================================================
# SEARCH BUTTON
# =========================================================

search_clicked = st.sidebar.button(
    "🔍 Find Recommended Doctors",
    use_container_width=True
)


# =========================================================
# SEARCH RESULTS
# =========================================================

if search_clicked:

    results = recommend_doctors(
        specialty=selected_specialty,
        location=selected_location,
        doctor_name=doctor_search,
        max_fee=max_fee,
        top_n=top_n
    )

    if len(results) == 0:

        st.warning(
            "😔 No doctors found with the selected filters."
        )

        st.info(
            "Try changing specialty, location or maximum fee."
        )

    else:

        st.success(
            f"✅ {len(results)} doctor(s) recommended!"
        )


        # ----------------------------------
        # Recommendation Cards
        # ----------------------------------

        for index, doctor in results.iterrows():

            score = int(
                doctor["score"]
            )


            st.markdown(
                '<div class="doctor-card">',
                unsafe_allow_html=True
            )


            st.subheader(
                f"👨‍⚕️ {doctor['name']}"
            )


            col1, col2, col3 = st.columns(3)


            with col1:

                st.write(
                    f"🩺 **Specialty**  \n"
                    f"{doctor['speciality']}"
                )


            with col2:

                st.write(
                    f"📍 **Location**  \n"
                    f"{doctor['location']}"
                )


            with col3:

                if pd.notna(
                    doctor["fee_numeric"]
                ):

                    st.write(
                        f"💰 **Consultation Fee**  \n"
                        f"Rs. {doctor['fee_numeric']:,.0f}"
                    )

                else:

                    st.write(
                        "💰 **Consultation Fee**  \n"
                        "Not available"
                    )


            # Designation

            if pd.notna(
                doctor["designation"]
            ):

                st.write(
                    f"🎓 **Designation:** "
                    f"{doctor['designation']}"
                )


            # Score

            st.markdown(
                f'<div class="score">'
                f'⭐ Recommendation Score: {score}/100'
                f'</div>',
                unsafe_allow_html=True
            )


            # Explanation

            reasons = []


            if selected_specialty != "All":

                reasons.append(
                    "Specialty matches"
                )


            if selected_location != "All":

                if selected_location.lower() in str(
                    doctor["location"]
                ).lower():

                    reasons.append(
                        "Location matches"
                    )


            if (
                pd.notna(
                    doctor["fee_numeric"]
                )
                and
                doctor["fee_numeric"] <= max_fee
            ):

                reasons.append(
                    "Within selected budget"
                )


            if reasons:

                st.write(
                    "✅ **Why recommended:** "
                    + " • ".join(reasons)
                )


            st.markdown(
                "</div>",
                unsafe_allow_html=True
            )


        # ----------------------------------
        # Download Results
        # ----------------------------------

        download_data = results.copy()

        download_data = download_data[
            [
                "name",
                "designation",
                "speciality",
                "location",
                "fee_numeric",
                "score"
            ]
        ]


        csv = download_data.to_csv(
            index=False
        )


        st.download_button(
            label="📥 Download Recommendations",
            data=csv,
            file_name="doctor_recommendations.csv",
            mime="text/csv"
        )


# =========================================================
# ANALYTICS
# =========================================================

st.divider()

st.header("📊 Doctor Analytics")


chart_col1, chart_col2 = st.columns(2)


# =========================================================
# SPECIALTY CHART
# =========================================================

with chart_col1:

    st.subheader(
        "🩺 Doctors by Specialty"
    )


    specialty_counts = (
        df["speciality"]
        .value_counts()
        .head(10)
    )


    st.bar_chart(
        specialty_counts
    )


# =========================================================
# LOCATION CHART
# =========================================================

with chart_col2:

    st.subheader(
        "📍 Doctors by Location"
    )


    location_counts = (
        df["location"]
        .value_counts()
        .head(10)
    )


    st.bar_chart(
        location_counts
    )


# =========================================================
# FEE ANALYSIS
# =========================================================

st.subheader(
    "💰 Consultation Fee Distribution"
)


fee_data = df[
    "fee_numeric"
].dropna()


if len(fee_data) > 0:

    fee_chart = pd.DataFrame(
        {
            "Consultation Fee": fee_data
        }
    )

    st.bar_chart(
        fee_chart,
        x=None,
        y="Consultation Fee"
    )


# =========================================================
# TOP SPECIALTIES TABLE
# =========================================================

st.subheader(
    "🏆 Most Available Specialties"
)


top_specialties = (
    df["speciality"]
    .value_counts()
    .head(15)
    .reset_index()
)


top_specialties.columns = [
    "Specialty",
    "Number of Doctors"
]


st.dataframe(
    top_specialties,
    use_container_width=True,
    hide_index=True
)


# =========================================================
# FOOTER
# =========================================================

st.divider()

st.caption(
    "⚠️ This application provides doctor recommendations "
    "based on the available dataset. It is not a medical "
    "diagnosis or treatment system. For medical concerns, "
    "consult a qualified healthcare professional."
)