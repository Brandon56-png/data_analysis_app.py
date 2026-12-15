import streamlit as st
import pandas as pd
import numpy as np
import importlib.util
import io
import os
from datetime import datetime

# Keep the app usable when the optional visualization dependency is absent.
PLOTLY_AVAILABLE = (
    importlib.util.find_spec("plotly.express") is not None
    and importlib.util.find_spec("plotly.graph_objects") is not None
)
if PLOTLY_AVAILABLE:
    import plotly.express as px
    import plotly.graph_objects as go

#==================================================

# 1.PAGE CONFIG & CUSTOM THEME

#==================================================

st.set_page_config(
    page_title="Data Analysis App",
    page_icon="📊",
    layout="wide",
    initial_sidebar_state="expanded",
)

#Custum CSS for Streamlit app
st.markdown("""
<style>
    /*Main background */
    .stApp {
        background-color: #161B22;
        border-right: 1px solid #30363D;
    }
      /* Sidebar styling */
    [data-testid="stSidebar"] {
        background-color: #161B22;
        border-right: 1px solid #30363D;
    }
     /* Buttons */
    .stButton>button {
        background-color: #238636;
        color: white;
        border-radius: 8px;
        border: none;
        transition: 0.3s;
    }
     .stButton>button:hover {
        background-color: #2EA043;
        box-shadow: 0 0 10px #2EA043;
    }
      /* Metrics */
    [data-testid="stMetricValue"] {
        color: #58A6FF;
        font-size: 2rem;
        font-weight: bold;
    }
      /* Tabs */
    .stTabs [data-baseweb="tab-list"] {
        gap: 24px;
    }
    .stTabs [data-baseweb="tab"] {
        height: 50px;
        white-space: pre-wrap;
        background-color: #161B22;
        border-radius: 4px 4px 0px 0px;
        gap: 1px;
        padding-top: 10px;
        padding-bottom: 10px;
    }
     .stTabs [aria-selected="true"] {
        background-color: #1F6FEB;
        color: white;
    }
</style>
""", unsafe_allow_html=True)

# Create a local directory for file storage if it doesn't exist
storage_dir = "saved_datasets"
if not os.path.exists(storage_dir):
    os.makedirs(storage_dir)

#==================================================

# 2. HELPER FUNCTIONS

#==================================================
def load_file(file):
    name = file.name
    try:
        if name.endswith('.csv'):
            return pd.read_csv(file)
        elif name.endswith('.xlsx'):
            return pd.read_excel(file)
        elif name.endswith('.json'):
            return pd.read_json(file)
    except Exception as e:
        st.error(f"Error loading file: {e}")
        return None
    
def to_excel_bytes(df):
    buf = io.BytesIO()
    with pd.ExcelWriter(buf, engine='openpyxl') as writer:
        df.to_excel(writer, index=False)
    return buf.getvalue()

#==================================================

# 3. NAVIGATION

#==================================================
st.sidebar.title("Data Analysis App")
st.sidebar.markdown("---")
page = st.sidebar.radio("Navigation", ["🏠 Home", "📁 File Storage", "📊 Data Analysis"])
st.sidebar.markdown("---")

#==================================================

# 4. Page: Home

#==================================================
if page == "🏠 Home":
    st.title("Welcome to the Data Analysis App")
    st.markdown("""
    ### Features:
    * **file storage**: upload, save, and manage your datasets securely in the app.
    * **data analysis**: Interactive visualizations, statistical summaries, and data filtering.
    * **Mobile Ready**: Add this URL to your phone's home screen for a native app experience.
""")
    col1, col2 = st.columns(2)
    with col1:
        st.info("**Get Started**\nGo to the **File Storage** tab to upload your first CSV or Excel file.")
    with col2:
        st.success("**Pro Tip**\nOn your phone, tap 'share' -> 'Add to Home Screen' to install this as an app")

#==================================================

# 5. Page: File Storage

#==================================================
elif page == "📁 File Storage":
    st.title("Data Storage")
    st.write("Upload new datasets or load previously saved ones.")

    tab1, tab2 = st.tabs(["Upload New Dataset", "Load Saved Dataset"])

    with tab1:
        uploaded_file = st.file_uploader("Upload CSV, Excel, or JSON", type=["csv", "xlsx", "xls", "json"])

        if uploaded_file is not None:
            df = load_file(uploaded_file)
            if df is not None:
                st.success(f"File '{uploaded_file.name}' loaded successfully!")
                st.dataframe(df.head(), use_container_width=True)

                # Save to local storage
                if st.button("💾 save to App Storage"):
                    save_path = os.path.join(storage_dir, uploaded_file.name)
                    df.to_csv(save_path, index=False)
                    st.success(f"File saved to local storage as '{uploaded_file.name}'")
                    st.rerun()

    with tab2:
        saved_files = os.listdir(storage_dir)
        if not saved_files:
            st.warning("No saved datasets found. Upload one in the 'Upload New' tab.")
        else:
            selected_file = st.selectbox("Select a dataset to load", saved_files)
            if selected_file:
                file_path = os.path.join(storage_dir, selected_file)
                df_saved = pd.read_csv(file_path)

                st.write(f"**Preview of {selected_file}**")
                st.dataframe(df_saved.head(), use_container_width=True)

                # Set the active dataset in session state for the Analysis page
                st.session_state['active_df'] = df_saved
                st.session_state['active_filename'] = selected_file

                col1, col2 = st.columns(2)
                with col1:
                    st.download_button(
                        "⬇️ Download Original",
                        df_saved.to_csv(index=False).encode('utf-8'),
                        selected_file,
                        "text/csv",
                    )
                with col2:
                    if st.button("🗑️ Delete File"):
                        os.remove(file_path)
                        st.success("File deleted.")
                        st.rerun()

                st.success("✅ This dataset is now loaded for analysis. Go to the **Data Analysis** page!")

# ==========================================

# 6. PAGE: DATA ANALYSIS

# ==========================================
elif page ==   "📊 Data Analysis":
    if not PLOTLY_AVAILABLE:
        st.error("Plotly is required for data visualizations. Install it with `pip install plotly`.")
        st.stop()

    st.title("📊 Data Analysis")
    
    #check if a dataset is loaded
    if 'active_df' not in st.session_state:
        st.warning("⚠️ No dataset loaded. Please go to the **File Storage** page and select a file to analyze.")
        st.stop()

    df = st.session_state['active_df']
    filename = st.session_state.get('active_filename', 'dataset')

    st.write(f"Currently analysing: **{filename}**")

    # Tabs for analysis
    tab_overview, tab_viz, tab_stats, tab_filter = st.tabs(
        ["📋 Overview", "📈 Visualize", "🧮 Statistics", "🧹 Filter & Export"]
    )

    #----Overview----
    with tab_overview:
        st.subheader("Dataset Overview")
        c1, c2, c3, c4 = st.columns(4)
        c1.metric("Rows", f"{df.shape[0]:,}")
        c2.metric("Columns", df.shape[1])
        c3.metric("Numeric Cols", df.select_dtypes(include=np.number).shape[1])
        c4.metric("Missing Cells", f"{int(df.isna().sum().sum()):,}")
        
        st.dataframe(df.head(10), use_container_width=True)

    with st.expander("Show Data Types & Missing Values"):
        summary = pd.DataFrame({
            "Data Type": df.dtypes.astype(str),
            "Non-Null": df.notna().sum(),
            "Missing": df.isna().sum(),
            "Missing %": (df.isna().mean() * 100).round(2).astype(str) + "%"
        })
        st.dataframe(summary, use_container_width=True)

    # --- Visualize ---
    with tab_viz:
        num_cols = df.select_dtypes(include=np.number).columns.tolist()
        cat_cols = df.select_dtypes(include=["object", "category", "bool"]).columns.tolist()
        
        chart_type = st.selectbox("Select Chart Type", ["Histogram", "Scatter Plot", "Box Plot", "Bar Chart", "Correlation Heatmap"])
        
        if chart_type == "Histogram" and num_cols:
            col = st.selectbox("Column", num_cols)
            fig = px.histogram(df, x=col, nbins=30, title=f"Distribution of {col}", color_discrete_sequence=['#58A6FF'])    
            st.plotly_chart(fig, use_container_width=True)
            
        elif chart_type == "Scatter Plot" and len(num_cols) >= 2:
            x = st.selectbox("X-Axis", num_cols, index=0)
            y = st.selectbox("Y-Axis", num_cols, index=1)
            fig = px.scatter(df, x=x, y=y, title=f"{y} vs {x}", color_discrete_sequence=['#58A6FF'])
            st.plotly_chart(fig, use_container_width=True)
        elif chart_type == "Box Plot" and num_cols:
            y = st.selectbox("Numeric Column", num_cols)
            x = st.selectbox("Group By (Optional)", ["None"] + cat_cols)
            fig = px.box(df, y=y, x=None if x == "None" else x, points="outliers", color_discrete_sequence=['#58A6FF'])
            st.plotly_chart(fig, use_container_width=True)
            
        elif chart_type == "Bar Chart" and cat_cols:
            col = st.selectbox("Categorical Column", cat_cols)
            top_n = st.slider("Top N", 3, 20, 10)
            counts = df[col].value_counts().head(top_n).reset_index()
            counts.columns = [col, "Count"]
            fig = px.bar(counts, x=col, y="Count", title=f"Top {top_n} Categories", color_discrete_sequence=['#58A6FF'])
            st.plotly_chart(fig, use_container_width=True)
            
        elif chart_type == "Correlation Heatmap" and len(num_cols) >= 2:
            corr = df[num_cols].corr()
            fig = px.imshow(corr, text_auto=".2f", aspect="auto", color_continuous_scale="RdBu_r", zmin=-1, zmax=1)
            st.plotly_chart(fig, use_container_width=True)
        else:
            st.info("Not enough numeric/categorical columns for this chart type.")
      
    # --- Statistics ---
    with tab_stats:
        num_cols = df.select_dtypes(include=np.number).columns.tolist()
        if num_cols:
            st.subheader("Descriptive Statistics")
            stats_df = df[num_cols].describe().T
            stats_df['median'] = df[num_cols].median()
            stats_df['skew'] = df[num_cols].skew()
            st.dataframe(stats_df, use_container_width=True)
        else:
            st.info("No numeric columns to analyze.")
    # --- Filter & Export ---
    with tab_filter:
        fdf = df.copy()
        
        st.subheader("Filter Data")
        filter_col = st.selectbox("Filter by Column", ["—"] + df.columns.tolist())
        
        if filter_col != "—":
            if pd.api.types.is_numeric_dtype(df[filter_col]):
                min_val, max_val = float(df[filter_col].min()), float(df[filter_col].max())
                if min_val < max_val:
                    val_range = st.slider("Select Range", min_val, max_val, (min_val, max_val))
                    fdf = fdf[(fdf[filter_col] >= val_range[0]) & (fdf[filter_col] <= val_range[1])]
            else:
                unique_vals = df[filter_col].dropna().unique().tolist()
                selected_vals = st.multiselect("Select Values", unique_vals, default=unique_vals[:min(5, len(unique_vals))])
                if selected_vals:
                    fdf = fdf[fdf[filter_col].isin(selected_vals)]
                    
        st.write(f"Showing **{len(fdf):,}** of **{len(df):,}** rows.")
        st.dataframe(fdf, use_container_width=True)
        
        st.subheader("Export Filtered Data")
        st.download_button(
            "⬇️ Download as CSV",   
            fdf.to_csv(index=False).encode('utf-8'),
            "filtered_data.csv",
            "text/csv",
            use_container_width=True
        )
