import pandas as pd
import requests
import random

class Patient:
    def __init__(self, id, age, sex, disease_state, cancer_stage, crispr_mutation, biomarker_value, is_outliers=False):
        self.id = id
        self.age = age
        self.sex = sex
        self.disease_state = disease_state
        self.cancer_stage = cancer_stage
        self.crispr_mutation = crispr_mutation
        self.biomarker_value = biomarker_value
        self.is_outliers = is_outliers

def generate_synthetic_data(num_patients):
    patient_list = []
    diseases = ['NSCLC','Breast Cancer','Melanoma','Diabetes',"Alzheimer's", "Parkinson's", 'Cardiovascular Disease', 'Chronic Kidney Disease', 'Leukemia', 'Rheumatoid Arthritis']
    stages = ['1', '2', '3', '4']
    mutations = ['EGFR Exon 19 Del', 'ALK Fusion', 'KRAS G12C', 'None']
    sexes = ['Male', 'Female']

    for i in range(num_patients):
        p = Patient(
            id=i + 1,
            age=random.randint(30, 85),
            sex=random.choice(sexes),
            disease_state=random.choice(diseases),
            cancer_stage=random.choice(stages),
            crispr_mutation=random.choice(mutations),
            biomarker_value=(round(random.gauss(150, 20), 2) if random.random() < 0.95 else round(random.choice([40, 300]), 2))
        )
        patient_list.append(p)

    return pd.DataFrame([vars(p) for p in patient_list])

def fetch_clinical_trials(condition, page_size=10):
    url = "https://clinicaltrials.gov/api/v2/studies"
    params = {"query.cond": condition, "pageSize": page_size, "fields": "NCTId,BriefTitle,Phase,OverallStatus,EligibilityCriteria"}
    
    try:
        response = requests.get(url, params=params, timeout=20)
        if response.status_code != 200:
            raise Exception(f"API returned status {response.status_code}")
        data = response.json()
        studies = data.get("studies", [])
        if not studies:
            return None

        trials = []
        for study in studies:
            protocol = study.get("protocolSection", {})
            identification = protocol.get("identificationModule", {})
            status = protocol.get("statusModule", {})
            eligibility = protocol.get("eligibilityModule", {})
            design = protocol.get("designModule", {})
            phases = design.get("phases", ["Unknown"])

            trials.append({
                "nct_id": identification.get("nctId", "Unknown"),
                "title": identification.get("briefTitle", "Unknown"),
                "phase": phases[0] if phases else "Unknown",
                "status": status.get("overallStatus", "Unknown"),
                "eligibility": eligibility.get("eligibilityCriteria", "No criteria provided")
            })
        return pd.DataFrame(trials)
    except Exception as e:
        raise e

def run_cohort_analysis(df, selected_diseases, selected_stages, min_age, max_age, use_crispr, crispr_input):
    cohort = df.loc[
        (df['disease_state'].isin(selected_diseases)) &
        (df['cancer_stage'].isin(selected_stages)) &
        (df['age'].between(min_age, max_age))
    ].copy()
    
    if use_crispr and crispr_input:
        # FIX: Normalize case for CRISPR filtering (The critic's catch)
        cohort['crispr_mutation'] = cohort['crispr_mutation'].astype(str).str.upper()
        crispr_input_upper = crispr_input.upper()
        cohort = cohort[cohort['crispr_mutation'] == crispr_input_upper]

    if cohort.empty:
        return None

    mean_val = cohort['biomarker_value'].mean()
    std_val = cohort['biomarker_value'].std()
    lower_bound = mean_val - (2 * std_val)
    upper_bound = mean_val + (2 * std_val)
    outliers = cohort[(cohort['biomarker_value'] < lower_bound) | (cohort['biomarker_value'] > upper_bound)]

    return {
        "cohort": cohort,
        "mean": mean_val,
        "std": std_val,
        "lower": lower_bound,
        "upper": upper_bound,
        "outliers": outliers
    }