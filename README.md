# 🏠 AI House Planner

An AI-powered Python application that generates intelligent 2D house floor plans based on user requirements. The project combines Google's Gemini AI with a mathematical layout engine to create optimized, functional, and Vastu-aware floor plans.

## ✨ Features

* 🤖 AI-assisted floor plan generation
* 📐 Automatic room placement and optimization
* 🏡 Customizable plot dimensions
* 🧭 Vastu compliance checking
* 📊 Mathematical coordinate-based layout generation
* 🎨 Interactive 2D floor plan visualization
* ⚡ Fast and user-friendly interface
* 📝 AI-generated layout suggestions

## 🛠️ Technologies Used

* Python
* Streamlit
* Google Gemini API
* Matplotlib
* NumPy
* JSON

## 🚀 Installation

1. Clone the repository:

```bash
git clone https://github.com/itzshubham06/AI_house_Planner.git
cd AI_house_Planner
```

2. Install the required packages:

```bash
pip install -r requirements.txt
```

3. Create a `.env` file and add your Gemini API key:

```env
GEMINI_API_KEY=YOUR_GEMINI_API_KEY
```

4. Run the application:

```bash
streamlit run app.py
```

## 📁 Project Structure

```
AI_house_Planner/
│── app.py
│── requirements.txt
│── README.md
│── .env.example
│── assets/
│── output/
│── utils/
└── layout_engine/
```

## 💡 How It Works

1. Enter the plot dimensions and house requirements.
2. Gemini AI analyzes the requirements.
3. The layout engine computes room coordinates mathematically.
4. The application validates the design and Vastu compliance.
5. The generated 2D floor plan is displayed interactively.

## 🔮 Future Enhancements

* 3D Floor Plan Generation
* Furniture Placement
* Cost Estimation
* Multi-floor Planning
* PDF/DWG Export
* Interior Design Suggestions

## 📄 License

This project is intended for educational and research purposes.
