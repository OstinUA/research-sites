import streamlit as st
import pandas as pd
import re
import io

def clean_url(url):
    if pd.isna(url):
        return ""
    url = str(url).strip().lower()
    url = re.sub(r'^[a-z0-9]+:\/\/', '', url)
    url = re.sub(r'^www\d*\.', '', url)
    url = url.split('/')[0]
    url = url.split('?')[0]
    url = url.split('#')[0]
    url = url.split(':')[0]
    return url.strip()

st.set_page_config(page_title="Domain Rank Checker")
st.title("Domain Rank Matcher")

db_file = st.file_uploader("1. Upload database file (top-1m.csv)", type=["csv"], key="db")
user_file = st.file_uploader("2. Upload your CSV file with domains", type=["csv"], key="user")

if db_file and user_file:
    with st.spinner('Processing...'):
        try:
            db_df = pd.read_csv(db_file, header=None, names=['Rank', 'Domain'])
            db_df['Clean_Domain'] = db_df['Domain'].astype(str).str.strip().str.lower()
            db_df = db_df.drop_duplicates(subset=['Clean_Domain'], keep='first')

            user_df = pd.read_csv(user_file, header=None)
            
            if user_df.empty:
                st.error("User file is empty.")
                st.stop()

            first_val = str(user_df.iloc[0, 0]).lower().strip()
            if first_val in ['url', 'domain', 'website', 'link']:
                user_df = user_df.iloc[1:].reset_index(drop=True)

            user_df['_original_order'] = range(len(user_df))
            site_column = user_df.columns[0]
            user_df.rename(columns={site_column: 'Domain'}, inplace=True)

            user_df['Clean_Domain'] = user_df['Domain'].apply(clean_url)

            final_df = pd.merge(user_df, db_df[['Clean_Domain', 'Rank']], on='Clean_Domain', how='left')
            final_df = final_df.sort_values(by='_original_order')
            final_df['Rank'] = final_df['Rank'].fillna(0).astype(int)

            output_df = final_df.drop(columns=['Clean_Domain', '_original_order'])

            st.success(f"Processing complete. Rows: {len(output_df)}.")

            csv_buffer = io.BytesIO()
            output_df.to_csv(csv_buffer, index=False, encoding='utf-8')

            st.download_button(
                label="Download result",
                data=csv_buffer.getvalue(),
                file_name="processed_domains.csv",
                mime="text/csv"
            )
        except Exception as e:
            st.error(f"An error occurred: {e}")
