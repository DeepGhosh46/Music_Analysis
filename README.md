# Spain Top 50 Song Lifecycle Dashboard 🎵

An interactive Streamlit application and analytics suite exploring song longevity, playlist rotation dynamics, and content maturity pathways (Explicit vs. Clean, Singles vs. Album Tracks) on Spain's Top 50 playlist.

Developed for **Atlantic Recording Corporation** to optimize release timing, marketing intensity, and catalog promotion strategies.

---

## 🚀 Getting Started

### 1. Prerequisites
Ensure you have Python 3.8+ installed.

### 2. Install Dependencies
Install the required libraries using pip:
```bash
pip install pandas openpyxl plotly streamlit
```

### 3. Run the Dashboard
Navigate to the project folder and start the Streamlit application:
```bash
streamlit run app.py
```
This will open the dashboard in your default browser at `http://localhost:8501`.

---

## 📁 Repository Structure
- `app.py`: Streamlit dashboard implementation (KPIs, Plotly charts, filters).
- `data_processor.py`: Data cleaning, casing normalization, metrics calculations, and lifecycle stage classification.
- `Atlantic_Spain.xlsx`: Raw playlist history dataset (Top 50 positions, song attributes, popularity).
- `.gitignore`: Prevents temporary and cache files from being tracked.

---

## 📊 Core Features & Analytical Modules
- **Overview & Song Lifecycles**: Detailed KPI metrics (longevity, time to peak, churn, RSI) and an interactive song entry timeline.
- **Playlist Churn & Volatility**: Tracking daily and monthly rotation patterns of tracks entering and exiting the Top 50.
- **Content Attribute comparisons**: Comparative survival analysis (longevity decay) for:
  - *Explicit vs. Clean* content.
  - *Single vs. Album Track* releases.
- **Track Duration Analysis**: Plotting the correlation between song length and active days.
