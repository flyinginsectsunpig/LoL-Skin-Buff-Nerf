import streamlit as st
import pandas as pd
import plotly.express as px
import sys
import os

# Add the root directory to the path so we can import utils
sys.path.append(os.path.abspath(os.path.join(os.path.dirname(__file__), '..')))
import utils

# Set page config
st.set_page_config(
    page_title="LoL Tracker - AI Change Classifier",
    page_icon="🤖",
    layout="wide",
    initial_sidebar_state="expanded"
)

# Apply custom CSS
utils.apply_custom_css()

# Page title
st.markdown("<div class='main-header'><h1 style='text-align: center; color: #C89B3C;'>AI Change Classifier</h1></div>", unsafe_allow_html=True)
st.markdown("<p style='text-align: center; margin-bottom: 30px;'>Automatically classify League of Legends patch changes using machine learning</p>", unsafe_allow_html=True)

# Load data
with st.spinner("Loading data and training model..."):
    patch_data = utils.load_patch_data()

    # Process data with AI model
    analyzed_data = utils.analyze_patch_changes_with_ai(patch_data)

# Check if model training was successful
if 'AI Classification' not in analyzed_data.columns:
    st.error("Failed to train AI model. Not enough labeled data available.")
    st.stop()

# Get stats on AI classifications
ai_class_counts = analyzed_data['AI Classification'].value_counts()
classified_count = len(analyzed_data[analyzed_data['AI Classification'] != 'Unknown'])
total_count = len(analyzed_data)
classification_rate = classified_count / total_count if total_count > 0 else 0

# Display info about the model
st.markdown("## About the AI Classifier")
st.info(
    """
    This AI model is trained to automatically detect whether a patch change is a buff, nerf, or bug fix based on its description.
    The model uses Natural Language Processing (NLP) techniques to analyze the text of patch notes.

    **How it works:**
    1. The model is trained on existing labeled data (patch changes already marked as buffs, nerfs, or bug fixes).
    2. It learns patterns in the text that are associated with each type of change.
    3. When presented with new, unlabeled changes, it predicts the most likely classification.
    """
)

# Display stats in cards
col1, col2, col3 = st.columns(3)

with col1:
    st.markdown(
        f"""
        <div class='stat-card'>
            <div class='card-title'>Classification Stats</div>
            <p><strong>Total Records:</strong> {total_count}</p>
            <p><strong>Classified Records:</strong> {classified_count}</p>
            <p><strong>Classification Rate:</strong> {classification_rate:.1%}</p>
        </div>
        """, 
        unsafe_allow_html=True
    )

with col2:
    # Create pie chart for AI classifications
    if 'Buff' in ai_class_counts or 'Nerf' in ai_class_counts or 'Bug Fix' in ai_class_counts:
        # Filter for only the main categories
        main_categories = ['Buff', 'Nerf', 'Bug Fix']
        filtered_counts = ai_class_counts[ai_class_counts.index.isin(main_categories)]

        if not filtered_counts.empty:
            fig = px.pie(
                values=filtered_counts.values,
                names=filtered_counts.index,
                title="Distribution of AI Classifications",
                color=filtered_counts.index,
                color_discrete_map={
                    'Buff': '#00CF91',
                    'Nerf': '#F03E3E',
                    'Bug Fix': '#FFCA28'
                }
            )
            fig.update_traces(textposition='inside', textinfo='percent+label')
            fig.update_layout(
                legend_title="Change Type",
                margin=dict(l=20, r=20, t=40, b=20),
                paper_bgcolor="rgba(0,0,0,0)",
                plot_bgcolor="rgba(0,0,0,0)",
                font=dict(color="white")
            )

            st.plotly_chart(fig, use_container_width=True)
        else:
            st.info("No classification data available for visualization")
    else:
        st.info("No classification data available for visualization")

with col3:
    # Display the count of each classification
    st.markdown(
        f"""
        <div class='stat-card'>
            <div class='card-title'>Classification Breakdown</div>
            <p><span class='champion-buff'>Buffs:</span> {ai_class_counts.get('Buff', 0)}</p>
            <p><span class='champion-nerf'>Nerfs:</span> {ai_class_counts.get('Nerf', 0)}</p>
            <p><span class='champion-bugfix'>Bug Fixes:</span> {ai_class_counts.get('Bug Fix', 0)}</p>
            <p>Unknown: {ai_class_counts.get('Unknown', 0)}</p>
        </div>
        """, 
        unsafe_allow_html=True
    )

# Interactive section: Test the classifier
st.markdown("## Test the Classifier")
st.write("Enter a patch change description to see how the AI classifies it:")

# Create a text input for the user to test the classifier
user_input = st.text_area("Enter patch note text here:", height=100)

if st.button("Classify Text"):
    if user_input:
        # Load model
        model = utils.create_change_classifier_model()

        if model:
            # Make prediction
            prediction = utils.classify_change(model, user_input)

            # Show result
            if prediction != 'Unknown':
                # Determine the color based on the prediction
                color = "#00CF91" if prediction == "Buff" else "#F03E3E" if prediction == "Nerf" else "#FFCA28"

                st.markdown(
                    f"""
                    <div style='padding: 20px; border-radius: 5px; background-color: #0A1428; border: 1px solid {color};'>
                        <h3>AI Classification Result</h3>
                        <p>The AI classifies this text as a <strong style='color: {color};'>{prediction}</strong>.</p>
                    </div>
                    """,
                    unsafe_allow_html=True
                )
            else:
                st.warning("The AI couldn't confidently classify this text. Try adding more details or using different wording.")
        else:
            st.error("Failed to load AI model. Please try again later.")
    else:
        st.warning("Please enter some text to classify.")

# Display classified changes
st.markdown("## Recently Classified Changes")

# Only select rows with AI classifications that aren't Unknown
classified_changes = analyzed_data[analyzed_data['AI Classification'].isin(['Buff', 'Nerf', 'Bug Fix'])]

if not classified_changes.empty:
    # Sort by version to show most recent first
    classified_changes = classified_changes.sort_values('version_num', ascending=False)

    # Show only the most recent 50 changes to avoid overwhelming the UI
    display_changes = classified_changes.head(50)

    # Group by version
    versions = display_changes['version'].unique()

    for version in versions:
        version_data = display_changes[display_changes['version'] == version]

        # Create expandable section for each version
        with st.expander(f"Patch {version} ({len(version_data)} classified changes)", expanded=(len(versions) == 1)):
            # Group by champion
            champions = sorted(version_data['Champion'].unique())

            for champion in champions:
                champion_data = version_data[version_data['Champion'] == champion]

                # Sort the data to prioritize Nerfs and Buffs over Bug Fixes
                def prioritize_ai_class(row):
                    if row['AI Classification'] == 'Nerf':
                        return 0
                    elif row['AI Classification'] == 'Buff':
                        return 1
                    elif row['AI Classification'] == 'Bug Fix':
                        return 2
                    else:
                        return 3

                # Apply the prioritization function to create a sort key column
                champion_data['sort_key'] = champion_data.apply(prioritize_ai_class, axis=1)
                champion_data = champion_data.sort_values(by='sort_key')
                champion_data = champion_data.drop('sort_key', axis=1)

                st.markdown(f"### {champion}")

                # Display changes in a formatted way
                for _, row in champion_data.iterrows():
                    # Determine CSS class based on AI classification
                    css_class = 'champion-buff' if row['AI Classification'] == 'Buff' \
                          else 'champion-nerf' if row['AI Classification'] == 'Nerf' \
                          else 'champion-bugfix' if row['AI Classification'] == 'Bug Fix' \
                          else ''

                    ability = row['Changes'] if not pd.isna(row['Changes']) else 'General'
                    details = row['Details'] if not pd.isna(row['Details']) else ''

                    # Format details by replacing semicolons with line breaks
                    if details:
                        formatted_details = details.replace('; ', '.<br>')
                        formatted_details = formatted_details.replace('..<br>', '.<br>')  # Fix double periods
                        formatted_details = formatted_details.replace('�', ' → ')
                    else:
                        formatted_details = ''

                    st.markdown(
                        f"""
                        <div class='patch-card'>
                            <div class='patch-header'>
                                <span><strong>{ability}</strong></span>
                                <span class='{css_class}'>{row['AI Classification']}</span>
                            </div>
                            <div class='patch-content'>
                                {formatted_details}
                            </div>
                        </div>
                        """, 
                        unsafe_allow_html=True
                    )
else:
    st.info("No changes have been classified by the AI yet. Try reloading the page or adding more labeled data.")

# Add interactive classifier training section
st.markdown("## Help Improve the AI")
st.write("You can help improve the classifier by providing your own labeled examples:")

col1, col2 = st.columns(2)

with col1:
    train_text = st.text_area("Enter patch note text:", height=100, key="train_text")

with col2:
    train_label = st.selectbox("Select the correct classification:", ["Buff", "Nerf", "Bug Fix"])

    st.info(
        """
        This feature would allow users to contribute to the training dataset.
        In a production application, these labeled examples would be stored
        and used to retrain the model periodically for improved accuracy.
        """
    )

# Submit button (for demonstration purposes)
if st.button("Submit Training Example"):
    if train_text:
        st.success(f"Thank you for your contribution! Your example has been labeled as a '{train_label}'.")
        st.info("In a production application, this would be saved to improve future model training.")
    else:
        st.warning("Please enter some text to submit as a training example.")

# Footer
st.markdown(
    """
    <div class='footer'>
        <p>League of Legends Tracker | Data last updated: 2025-03-10</p>
        <p>Disclaimer: This is an unofficial fan project. League of Legends is a registered trademark of Riot Games, Inc.</p>
    </div>
    """,
    unsafe_allow_html=True
)