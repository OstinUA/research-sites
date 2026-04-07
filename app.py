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

st.set_page_config(page_title="Domain Toolkit", layout="wide")

# Sidebar for the common database file
st.sidebar.title("Configuration")
db_file = st.sidebar.file_uploader("Upload database file (top-1m.csv)", type=["csv"], key="db")

st.title("Domain Toolkit")

# Create two profiles using tabs
tab1, tab2 = st.tabs(["Profile 1: Match Domains", "Profile 2: Random Sampling"])

# --- Profile 1: Existing Logic ---
with tab1:
    st.header("Match Domains against Database")
    user_file = st.file_uploader("Upload your CSV file with domains", type=["csv"], key="user")

    if db_file and user_file:
        with st.spinner('Processing...'):
            try:
                # Reset file pointer to beginning in case it was read by another tab
                db_file.seek(0)
                db_df = pd.read_csv(db_file, header=None, names=['Rank', 'Domain'])
                db_df['Clean_Domain'] = db_df['Domain'].astype(str).str.strip().str.lower()
                db_df = db_df.drop_duplicates(subset=['Clean_Domain'], keep='first')

                user_df = pd.read_csv(user_file, header=None)
                
                if user_df.empty:
                    st.error("User file is empty.")
                else:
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

                    st.success(f"Processing complete. Rows matched: {len(output_df)}.")

                    csv_buffer = io.BytesIO()
                    output_df.to_csv(csv_buffer, index=False, encoding='utf-8')

                    st.download_button(
                        label="Download matched result",
                        data=csv_buffer.getvalue(),
                        file_name="processed_domains.csv",
                        mime="text/csv",
                        key="download_tab1"
                    )
            except Exception as e:
                st.error(f"An error occurred: {e}")
    elif not db_file:
        st.info("Please upload the database file (top-1m.csv) in the sidebar to begin.")

# --- Profile 2: Random Sampling Logic ---
with tab2:
    st.header("Extract Random Sample by Rank Range")
    
    col1, col2, col3 = st.columns(3)
    with col1:
        min_rank = st.number_input("Min Rank", min_value=1, value=1, step=1)
    with col2:
        max_rank = st.number_input("Max Rank", min_value=1, value=10000, step=1)
    with col3:
        sample_size = st.number_input("Sample Size (Rows)", min_value=1, value=100, step=1)
        
    if db_file:
        if st.button("Generate Random Sample"):
            if min_rank > max_rank:
                st.error("Min Rank cannot be greater than Max Rank.")
            else:
                with st.spinner('Generating sample...'):
                    try:
                        # Reset file pointer to beginning
                        db_file.seek(0)
                        db_df = pd.read_csv(db_file, header=None, names=['Rank', 'Domain'])
                        
                        # Filter dataframe by the specified rank range
                        filtered_df = db_df[(db_df['Rank'] >= min_rank) & (db_df['Rank'] <= max_rank)]
                        
                        if filtered_df.empty:
                            st.warning("No domains found in this rank range.")
                        else:
                            # Ensure we don't try to sample more rows than available
                            actual_sample_size = min(sample_size, len(filtered_df))
                            
                            # Extract random rows
                            sampled_df = filtered_df.sample(n=actual_sample_size)
                            # Sort by Rank to keep the output organized
                            sampled_df = sampled_df.sort_values(by='Rank')
                            
                            st.success(f"Successfully generated a random sample of {actual_sample_size} domains.")
                            
                            # Preview
                            st.dataframe(sampled_df.head(10))
                            
                            csv_buffer_sample = io.BytesIO()
                            # header=False keeps the output format identical to top-1m.csv
                            sampled_df.to_csv(csv_buffer_sample, index=False, encoding='utf-8', header=False)
                            
                            st.download_button(
                                label="Download random sample",
                                data=csv_buffer_sample.getvalue(),
                                file_name=f"random_sample_{min_rank}_to_{max_rank}.csv",
                                mime="text/csv",
                                key="download_tab2"
                            )
                    except Exception as e:
                        st.error(f"An error occurred: {e}")
    else:
        st.info("Please upload the database file (top-1m.csv) in the sidebar to use this feature.")
