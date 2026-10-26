import numpy as np

def filter_cohort(df, diseases, stages, min_age, max_age, crispr_mutation=None):
    cohort = df.loc[
        (df['disease_state'].isin(diseases)) &
        (df['cancer_stage'].isin(stages)) &
        (df['age'].between(min_age, max_age))
    ].copy()
    if crispr_mutation:
        cohort = cohort[cohort['crispr_mutation'] == crispr_mutation]
    return cohort

def compute_stats(cohort):
    mean_val = cohort['biomarker_value'].mean()
    std_val = cohort['biomarker_value'].std()
    lower = mean_val - (2 * std_val)
    upper = mean_val + (2 * std_val)
    outliers = cohort[
        (cohort['biomarker_value'] < lower) |
        (cohort['biomarker_value'] > upper)
    ]
    return {
        'mean': mean_val, 'std': std_val,
        'lower': lower, 'upper': upper
    }, outliers