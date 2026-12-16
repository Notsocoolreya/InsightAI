
import streamlit as st
import plotly.express as px

from modules.database import (
    execute_query,
    get_database_schema,
)

from modules.chart_theme import (
    COLORS,
    style_chart,
)


# ==========================================
# SQL WORKSPACE STYLES
# ==========================================

def apply_sql_styles():

    st.html("""
    <style>

    .sql-header {
        background: linear-gradient(
            115deg,
            #3B1D75,
            #6D28D9,
            #4F46E5
        );

        border: 1px solid #A78BFA;
        border-radius: 24px;

        padding: 28px 32px;
        margin-bottom: 20px;

        box-shadow:
            0 12px 32px rgba(76,29,149,0.15);
    }

    .sql-eyebrow {
        color: #DDD6FE;
        font-size: 10px;
        font-weight: 750;
        letter-spacing: 2px;
        margin-bottom: 10px;
    }

    .sql-title {
        font-family: "Outfit", sans-serif;
        color: #FFFFFF;
        font-size: clamp(28px, 4vw, 38px);
        font-weight: 750;
        letter-spacing: -1px;
        margin-bottom: 8px;
    }

    .sql-description {
        color: #E0E7FF;
        font-size: 14px;
        line-height: 1.8;
    }

    .st-key-sql_editor_panel,
    .st-key-sql_schema_panel,
    .st-key-sql_results_panel,
    .st-key-sql_visualization_panel {

        background: linear-gradient(
            145deg,
            #F0EAFF,
            #E5E7FF
        ) !important;

        border: 1px solid #D8CCF4 !important;
        border-radius: 22px;
        padding: 20px;

        box-shadow:
            0 8px 25px rgba(76,29,149,0.07);
    }

    .sql-section-kicker {
        color: #6D28D9;
        font-size: 10px;
        font-weight: 800;
        letter-spacing: 1.5px;
        margin-bottom: 7px;
    }

    .sql-section-title {
        font-family: "Outfit", sans-serif;
        color: #312E81;
        font-size: 23px;
        font-weight: 750;
        letter-spacing: -0.5px;
        margin-bottom: 8px;
    }

    .sql-section-description {
        color: #65558A;
        font-size: 13px;
        line-height: 1.7;
        margin-bottom: 14px;
    }

    /* SQL CODE EDITOR */

    .st-key-sql_editor textarea {

        background: #21163E !important;
        color: #EDE9FE !important;

        font-family:
            "JetBrains Mono",
            "Cascadia Code",
            Consolas,
            monospace !important;

        font-size: 14px !important;
        font-weight: 500;
        line-height: 1.85 !important;

        border: 1px solid #62478C !important;
        border-radius: 13px !important;

        padding: 16px !important;
        caret-color: #C4B5FD;

        tab-size: 4;
    }

    .st-key-sql_editor textarea:focus {

        border-color: #A78BFA !important;

        box-shadow:
            0 0 0 3px rgba(124,58,237,0.15);
    }

    .st-key-sql_editor textarea::selection {

        background: #6D28D9;
        color: #FFFFFF;
    }

    /* RUN QUERY BUTTON */

    .st-key-run_sql_query button {

        background: linear-gradient(
            120deg,
            #7C3AED,
            #4F46E5
        ) !important;

        border: 1px solid #8B5CF6 !important;
        border-radius: 12px;

        color: #FFFFFF !important;

        box-shadow:
            0 5px 18px rgba(109,40,217,0.20);
    }

    .st-key-run_sql_query button p {

        color: #FFFFFF !important;
        font-weight: 700;
    }

    .st-key-run_sql_query button:hover {

        background: linear-gradient(
            120deg,
            #6D28D9,
            #4338CA
        ) !important;
    }

    /* SAMPLE QUERY BUTTON */

    .st-key-load_sql_sample button {

        background: #DDD6FE !important;
        border: 1px solid #C4B5FD !important;

        color: #5B21B6 !important;
        border-radius: 11px;
        box-shadow: none !important;
    }

    .st-key-load_sql_sample button p {

        color: #5B21B6 !important;
        font-weight: 650;
    }

    /* READ-ONLY DATABASE NOTICE */

    .sql-security-note {

        display: flex;
        align-items: center;
        gap: 9px;

        background: #E0E7FF;
        border: 1px solid #C7D2FE;

        border-radius: 12px;
        padding: 12px 14px;

        color: #4338CA;
        font-size: 12px;
        font-weight: 600;
        line-height: 1.7;

        margin-top: 8px;
        margin-bottom: 10px;
    }

    /* QUERY RESULT SUMMARY */

    .sql-result-summary {

        display: flex;
        align-items: center;
        gap: 10px;

        background: #EDE9FE;
        border: 1px solid #C4B5FD;

        border-radius: 12px;
        padding: 12px 15px;

        color: #5B21B6;
        font-size: 13px;
        font-weight: 650;

        margin-bottom: 14px;
    }

    .sql-result-dot {

        width: 8px;
        height: 8px;
        flex-shrink: 0;

        background: #059669;
        border-radius: 50%;

        box-shadow:
            0 0 0 4px rgba(5,150,105,0.12);
    }

    /* CHART PANEL */

    .st-key-sql_visualization_panel
    [data-testid="stPlotlyChart"] {

        background: transparent !important;
        border: none !important;
        box-shadow: none !important;
    }

    /* FOOTER */

    .sql-footer {

        text-align: center;
        color: #65558A;

        font-size: 10px;
        font-weight: 650;
        letter-spacing: 1.2px;

        border-top: 1px solid #D8CCF4;

        padding: 18px 0;
        margin-top: 24px;
    }

    @media (max-width: 768px) {

        .sql-header {
            padding: 22px;
        }

        .st-key-sql_editor_panel,
        .st-key-sql_schema_panel,
        .st-key-sql_results_panel,
        .st-key-sql_visualization_panel {
            padding: 14px;
        }
    }

    </style>
    """)


# ==========================================
# PREBUILT BUSINESS QUERIES
# ==========================================

# The existing database backend exposes the uploaded data as dataset.
TABLE = '"dataset"'


def quote_identifier(name):
    return '"' + str(name).replace('"', '""') + '"'


def build_queries(schema, metric=None, group=None):
    queries = {
        "Preview dataset": f"SELECT * FROM {TABLE} LIMIT 10;",
        "Count records": f"SELECT COUNT(*) AS row_count FROM {TABLE};",
    }
    if group is not None:
        g = quote_identifier(group)
        queries["Frequency analysis"] = f"SELECT {g}, COUNT(*) AS frequency FROM {TABLE} GROUP BY {g} ORDER BY frequency DESC LIMIT 100;"
        queries["Missing values"] = f"SELECT COUNT(*) - COUNT({g}) AS null_count FROM {TABLE};"
    if metric is not None:
        m = quote_identifier(metric)
        queries["Numerical summary"] = f"SELECT COUNT({m}) AS valid_count, MIN({m}) AS minimum, MAX({m}) AS maximum, AVG({m}) AS average FROM {TABLE};"
        queries["Top 10 records"] = f"SELECT * FROM {TABLE} WHERE {m} IS NOT NULL ORDER BY {m} DESC LIMIT 10;"
        if group is not None:
            queries["Group analysis"] = f"SELECT {g}, COUNT({m}) AS valid_count, AVG({m}) AS average_value, SUM({m}) AS total_value FROM {TABLE} GROUP BY {g} ORDER BY average_value DESC LIMIT 100;"
    return queries


def load_sample_query(query):
    st.session_state["sql_editor"] = query
    st.session_state.pop("sql_result", None)


# ==========================================
# SQL PLAYGROUND
# ==========================================

def render_sql_page(df):

    apply_sql_styles()
    try:
        schema = get_database_schema(df)
        # Support the backend's name/type schema and common display labels.
        fields = {str(c).strip().lower(): c for c in schema.columns}
        name_key = next(fields[k] for k in ("name", "column", "column name", "column_name") if k in fields)
        type_key = next(fields[k] for k in ("sql data type", "type", "data type", "data_type", "datatype") if k in fields)
        names = schema[name_key].astype(str).tolist()
        numeric = [str(row[name_key]) for _, row in schema.iterrows()
                   if any(t in str(row[type_key]).upper() for t in ("INT", "REAL", "FLOAT", "DOUBLE", "NUMERIC", "DECIMAL"))]
    except Exception as error:
        st.error(f"Unable to load database schema: {type(error).__name__}: {error}")
        return


    # ======================================
    # HEADER
    # ======================================

    st.html("""
    <div class="sql-header">

        <div class="sql-eyebrow">
            DATABASE INTELLIGENCE
        </div>

        <div class="sql-title">
            SQL Playground
        </div>

        <div class="sql-description">
            Query your data with precision.
            Discover meaningful patterns, explore
            business performance and transform
            SQL results into interactive visualizations.
        </div>

    </div>
    """)

    # ======================================
    # DATABASE METRICS
    # ======================================

    c1, c2, c3 = st.columns(3)

    c1.metric(
        "Database Engine",
        "SQLite",
    )

    c2.metric(
        "Active Table",
        "Uploaded data",
    )

    c3.metric(
        "Available Records",
        f"{len(df):,}",
    )

    st.divider()

    # ======================================
    # EDITOR AND SCHEMA
    # ======================================

    left, right = st.columns(
        [2, 1],
        gap="medium",
    )

    with right:

        with st.container(
            border=True,
            key="sql_schema_panel",
        ):

            st.html("""
            <div class="sql-section-kicker">
                DATABASE STRUCTURE
            </div>

            <div class="sql-section-title">
                Database Schema
            </div>

            <div class="sql-section-description">
                Explore available columns and
                their database types.
            </div>
            """)

            try:

                schema = get_database_schema(df)

                st.dataframe(
                    schema,
                    hide_index=True,
                    use_container_width=True,
                    height=380,
                )

            except Exception as error:

                st.error(
                    f"Unable to load schema: {error}"
                )

            st.caption(
                "Use these standardized column names "
                "when writing SQL queries."
            )

    with left:

        with st.container(
            border=True,
            key="sql_editor_panel",
        ):

            st.html("""
            <div class="sql-section-kicker">
                INTERACTIVE QUERY WORKSPACE
            </div>

            <div class="sql-section-title">
                Query Editor
            </div>

            <div class="sql-section-description">
                Start with a dataset-aware query
                or write your own SQL statement.
            </div>
            """)

            st.caption('SQL table name: `dataset` (internal name for any uploaded dataset).')
            c1, c2 = st.columns(2)
            group = c1.selectbox("Grouping / inspection column", names, key="sql_dynamic_group") if names else None
            metric = c2.selectbox("Numerical metric", numeric, key="sql_dynamic_metric") if numeric else None
            if not numeric:
                c2.caption("No numeric SQL columns detected.")
            queries = build_queries(schema, metric, group)
            selected = st.selectbox("Choose a sample query", list(queries), key="sql_sample_query")
            st.button("Load Sample Query", on_click=load_sample_query,
                      args=(queries[selected],), key="load_sql_sample", use_container_width=True)
            if "sql_editor" not in st.session_state:
                st.session_state["sql_editor"] = queries["Preview dataset"]

            query = st.text_area(
                "Write your SQL query",
                key="sql_editor",
                height=260,
            )

            st.html("""
            <div class="sql-security-note">
                ◈ Read-only workspace.
                SELECT and WITH queries are supported.
            </div>
            """)

            st.caption(
                "Examples use the uploaded schema. Missing-value queries count SQL NULLs, not blank strings."
            )

            if st.button(
                "▶ Run Query",
                type="primary",
                use_container_width=True,
                key="run_sql_query",
            ):

                st.session_state.pop(
                    "sql_result",
                    None,
                )

                if not query.strip():

                    st.warning(
                        "Please enter a SQL query."
                    )

                else:

                    try:

                        with st.spinner(
                            "Executing SQL query..."
                        ):

                            result = execute_query(
                                df,
                                query,
                            )

                        st.session_state[
                            "sql_result"
                        ] = result

                        st.success(
                            f"Query executed successfully. "
                            f"{len(result):,} rows returned."
                        )

                    except Exception as error:

                        st.error(
                            f"SQL Error: {error}"
                        )

    # ======================================
    # QUERY RESULTS
    # ======================================

    if "sql_result" in st.session_state:

        result = st.session_state["sql_result"]

        st.divider()

        with st.container(
            border=True,
            key="sql_results_panel",
        ):

            st.html("""
            <div class="sql-section-kicker">
                QUERY OUTPUT
            </div>

            <div class="sql-section-title">
                Query Results
            </div>
            """)

            st.html(f"""
            <div class="sql-result-summary">

                <span class="sql-result-dot"></span>

                Query completed successfully
                · {len(result):,} rows
                · {len(result.columns)} columns

            </div>
            """)

            if result.attrs.get("truncated"):

                st.warning(
                    "Only the first 10,000 result rows "
                    "are displayed and exported."
                )

            if result.empty:

                st.info(
                    "The query executed successfully "
                    "but returned no matching records."
                )

            st.dataframe(
                result,
                hide_index=True,
                use_container_width=True,
            )

            st.download_button(
                "Download Query Results",
                data=result.to_csv(
                    index=False
                ).encode("utf-8"),
                file_name="insightai_sql_results.csv",
                mime="text/csv",
                use_container_width=True,
                key="download_sql_results",
            )

        # ==================================
        # VISUALIZE QUERY RESULTS
        # ==================================

        numeric_columns = (
            result.select_dtypes(
                include="number"
            ).columns.tolist()
        )

        if (
            len(result.columns) >= 2
            and numeric_columns
            and not result.empty
            and result.columns.is_unique
        ):

            with st.container(
                border=True,
                key="sql_visualization_panel",
            ):

                st.html("""
                <div class="sql-section-kicker">
                    VISUAL INTELLIGENCE
                </div>

                <div class="sql-section-title">
                    Visualize Query Results
                </div>

                <div class="sql-section-description">
                    Transform your SQL output into
                    meaningful interactive charts.
                </div>
                """)

                c1, c2, c3 = st.columns(3)

                x_column = c1.selectbox(
                    "X-axis",
                    result.columns.tolist(),
                )

                y_column = c2.selectbox(
                    "Y-axis",
                    numeric_columns,
                )

                chart_type = c3.selectbox(
                    "Chart Type",
                    ["Bar", "Line", "Scatter"],
                )

                chart_data = result.head(500)

                if len(result) > 500:

                    st.caption(
                        "Chart displays the first "
                        "500 result rows."
                    )

                chart_functions = {
                    "Bar": px.bar,
                    "Line": px.line,
                    "Scatter": px.scatter,
                }

                fig = chart_functions[chart_type](
                    chart_data,
                    x=x_column,
                    y=y_column,
                    color_discrete_sequence=COLORS,
                    title=f"{y_column} by {x_column}",
                )

                # ==================================
                # ROYAL LAVENDER CHART STYLING
                # ==================================

                if chart_type == "Bar":

                    is_profit_metric = (
                        "profit" in str(y_column).lower()
                    )

                    if is_profit_metric:

                        bar_colors = [
                            "#B91C1C"
                            if value is not None and value < 0
                            else "#7C3AED"
                            for value in chart_data[y_column]
                        ]

                    else:

                        bar_colors = "#7C3AED"

                    fig.update_traces(
                        marker_color=bar_colors,
                        marker_line_color="#5B21B6",
                        marker_line_width=0.5,
                        opacity=0.90,
                    )

                elif chart_type == "Line":

                    fig.update_traces(
                        line=dict(
                            color="#7C3AED",
                            width=3,
                        ),
                        mode="lines+markers",
                        marker=dict(
                            color="#4F46E5",
                            size=7,
                        ),
                    )

                elif chart_type == "Scatter":

                    fig.update_traces(
                        marker=dict(
                            color="#7C3AED",
                            size=10,
                            opacity=0.75,
                            line=dict(
                                color="#C4B5FD",
                                width=1,
                            ),
                        ),
                    )

                fig = style_chart(fig)

                fig.update_layout(
                    height=420,
                    showlegend=False,
                    hoverlabel=dict(
                        bgcolor="#EDE9FE",
                        bordercolor="#A78BFA",
                        font_color="#312E81",
                    ),
                )

                st.plotly_chart(
                    fig,
                    use_container_width=True,
                    theme=None,
                    config={
                        "displayModeBar": False,
                        "responsive": True,
                    },
                )

        elif not result.empty:

            st.caption(
                "Visualization requires at least two "
                "uniquely named columns, including "
                "one numeric column."
            )

    # ======================================
    # FOOTER
    # ======================================

    st.html("""
    <div class="sql-footer">
        ✦ INSIGHTAI &nbsp; · &nbsp;
        QUERY. EXPLORE. DISCOVER.
    </div>
    """)
