import streamlit as st
import matplotlib.pyplot as plt
import pandas as pd
from prism_engine import generate_synthetic_data, fetch_clinical_trials, run_cohort_analysis
from prism_mysql import save_pipeline_run

st.title("PRISM: Advanced Clinical Pipeline")

if "filtered_cohort" not in st.session_state:
    st.session_state.filtered_cohort = None
if "summary_stats" not in st.session_state:
    st.session_state.summary_stats = None
if "outliers" not in st.session_state:
    st.session_state.outliers = None
if "trials_df" not in st.session_state:
    st.session_state.trials_df = None

st.subheader("Clinical Trial Fetcher (ClinicalTrials.gov)")
condition = st.text_input("Enter Condition (e.g., NSCLC)", "NSCLC")
fetch_button = st.button("Fetch Trials")

if fetch_button:
    with st.spinner(f"Fetching trials for {condition}..."):
        try:
            trials_df = fetch_clinical_trials(condition)
            if trials_df is not None:
                st.session_state.trials_df = trials_df
                st.success(f"Fetched {len(trials_df)} trials for {condition}.")
            else:
                st.warning("No trials found.")
        except Exception as e:
            st.error(f"Error fetching trials: {e}")

if st.session_state.trials_df is not None:
    selected_nct = st.selectbox("Select a Trial", st.session_state.trials_df["nct_id"].tolist())
    selected_trial = st.session_state.trials_df[st.session_state.trials_df["nct_id"] == selected_nct].iloc[0]
    st.write(f"**{selected_trial['title']}**")
    st.write(f"Phase: {selected_trial['phase']} | Status: {selected_trial['status']}")
    with st.expander("View Eligibility Criteria"):
        st.write(selected_trial["eligibility"])

st.subheader("Cohort Filters")
selected_diseases = st.multiselect("Select Disease", ['NSCLC', 'Breast Cancer', 'Melanoma', 'Diabetes', "Alzheimer's", "Parkinson's", 'Cardiovascular Disease', 'Chronic Kidney Disease', 'Leukemia', 'Rheumatoid Arthritis'], default=['NSCLC']) 
selected_stages = st.multiselect("Select Stage", ['1', '2', '3', '4'], default=['1', '2'])
min_age, max_age = st.slider("Age Range", 18, 90, (40, 70))
num_patients = st.number_input("Number of Patients to Simulate", min_value=100, max_value=5000, value=2000, step=100)

st.subheader("CRISPR Integration (Optional)")
use_crispr = st.checkbox("Filter by CRISPR Mutation")
crispr_input = ""
if use_crispr:
    crispr_input = st.text_input("Enter Mutation (from CRISPR Simulator)", "EGFR Exon 19 Del")

run_button = st.button("Run Pipeline")

if run_button:
    df = generate_synthetic_data(num_patients)
    df = df.reset_index(drop=True)
    
    result = run_cohort_analysis(df, selected_diseases, selected_stages, min_age, max_age, use_crispr, crispr_input)
    
    if result:
        st.session_state.filtered_cohort = result["cohort"]
        st.session_state.summary_stats = {
            'mean': result["mean"],
            'std': result["std"],
            'lower': result["lower"],
            'upper': result["upper"]
        }
        st.session_state.outliers = result["outliers"]
        
        disease_str = ", ".join(selected_diseases) if selected_diseases else "All"
        save_pipeline_run(disease_str, len(result["cohort"]), result["mean"], result["std"], len(result["outliers"]))
    else:
        st.warning("No patients match the selected criteria. Please broaden your filter.")

if st.session_state.filtered_cohort is not None:
    st.divider()
    st.subheader("PRISM Dashboard")
    tab1, tab2, tab3 = st.tabs(["Cohort Explorer", "Baseline Summary", "Safety Alerts"])

    with tab1:
        st.dataframe(st.session_state.filtered_cohort)
        fig4, ax4 = plt.subplots(figsize=(6, 6))
        st.session_state.filtered_cohort.groupby('cancer_stage').size().plot(kind='pie', autopct='%1.1f%%', ax=ax4)
        ax4.set_title("Cohort by Cancer Stage")
        ax4.set_ylabel("")
        st.pyplot(fig4)
        plt.close(fig4)

    with tab2:
        stats = st.session_state.summary_stats
        col1, col2, col3 = st.columns(3)
        with col1:
            st.metric("Cohort Size", len(st.session_state.filtered_cohort))
        with col2:
            st.metric("Mean Biomarker", f"{stats['mean']:.2f}")
        with col3:
            st.metric("Normal Range", f"{stats['lower']:.2f} - {stats['upper']:.2f}")

        fig2, ax2 = plt.subplots(figsize=(8, 4))
        ax2.hist(st.session_state.filtered_cohort['biomarker_value'], bins=20, color='steelblue', edgecolor='black')
        ax2.axvline(stats['mean'], color='red', linestyle='--', label=f"Mean: {stats['mean']:.2f}")
        ax2.axvline(stats['lower'], color='orange', linestyle=':', label=f"Lower: {stats['lower']:.2f}")
        ax2.axvline(stats['upper'], color='orange', linestyle=':', label=f"Upper: {stats['upper']:.2f}")
        ax2.set_title("Biomarker Distribution")
        ax2.set_xlabel("Biomarker Value")
        ax2.set_ylabel("Patient Count")
        ax2.legend()
        st.pyplot(fig2)
        plt.close(fig2)

        fig3, ax3 = plt.subplots(figsize=(8, 4))
        ax3.scatter(st.session_state.filtered_cohort['age'], st.session_state.filtered_cohort['biomarker_value'], alpha=0.5, color='teal')
        ax3.set_title("Age vs Biomarker Value")
        ax3.set_xlabel("Age")
        ax3.set_ylabel("Biomarker Value")
        st.pyplot(fig3)
        plt.close(fig3)

    with tab3:
        outliers = st.session_state.outliers
        if outliers is None:
            st.warning("No outlier data is available.")
        else:
            st.dataframe(outliers)
            fig, ax = plt.subplots(figsize=(6, 3))
            normal_count = len(st.session_state.filtered_cohort) - len(outliers)
            outlier_count = len(outliers)
            ax.bar(["Normal", "Outlier"], [normal_count, outlier_count], color=["blue", "red"])
            ax.set_title("Cohort Safety Profile")
            ax.set_ylabel("Patient Count")
            st.pyplot(fig)
            plt.close(fig)

st.divider()
st.caption("⚠️ **DISCLAIMER:** This tool is for educational and clinical decision support purposes only.")
st.caption("It is NOT a substitute for professional medical advice, diagnosis, or treatment.")
st.caption("All outputs, calculations, and triage recommendations must be independently verified by a qualified healthcare provider.")
st.caption("Do not prescribe or make clinical decisions based solely on this software.")