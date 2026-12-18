## Would you survive the Titanic?

Approximately 1,500 people lost their lives when the Titanic sank on her maiden voyage, but on the flip side about 710 people survived.

Let's take a hypothetical situation and say you were on the Titanic. Would you have survived?

This is an interactive Streamlit app that puts you on board, walks you through the night of 14 April 1912, and then uses a machine-learning model trained on real passenger records to work out your chances.

Live demo here: https://wouldyousurvivethetitanic-oluwatomiomotoso.streamlit.app/

-------------------------------------------------

## What you can do

1. **Board the ship.** Pick your class from three ticket cards, your port (Southampton, Cherbourg or Queenstown) and your fare. Then say who you are and who's travelling with you. A souvenir boarding pass updates live as you go.
2. **Live the night.** Scrub through 10 moments from 11:40 PM to 4:10 AM, or press *Play it all*. The ship tilts and sinks, lifeboats appear on the water as they're launched (using historical launch times and head-count estimates), and a "Where you are" panel tells the story from your class, age and family.
3. **Find out your fate.** You get a survival gauge, "100 versions of you" (how many make it home), and a dice roll that lets you live the night once at your odds. When you survive, it puts you in a real lifeboat.
4. **Explore:**
   - **What if…** shows which single change would have saved you, how your odds move with age, and a sandbox to build an alternate you.
   - **Your doppelgängers** are the real passengers most like you, and what happened to them.
   - **People like you** compares survival rates by class, sex and age band.
   - **Under the hood** gives cross-validated scores and which inputs matter most.

------------------

## The model

`models/train_model.py` trains a gradient-boosting pipeline on `Res/train.csv` (891 passengers) using all seven inputs the app asks for: class, sex, age, siblings/spouse, parents/children, fare and port. It takes the raw values ("male", "S", …) directly, so the app and the model can't get out of sync.

| | Accuracy | ROC AUC | F1 |
|---|---|---|---|
| 5-fold CV, repeated 3× | 82.9% | 0.871 | 0.761 |

> **Fixed in this version:** the old `titanic_full_pipeline.pkl` only used *Age* and *Fare*. Its preprocessor dropped Pclass/SibSp/Parch, and it was trained on Sex/Embarked encoded as 0/1/2 while the app sent "male"/"S", so those got ignored too. Changing class or sex in the old app never changed the prediction.

To retrain (rewrites the model and `models/model_card.json`):

```bash
python models/train_model.py
```

------------------

## Requirements
- Python 3.10+
- Streamlit 1.51+
- scikit-learn 1.7.2 (the saved model is pickled with this version)
- pandas, numpy, joblib, altair

Install dependencies with:

```bash
pip install -r requirements.txt
```

## How to Run
1. Clone this project or download the code.
2. Run the app with:
```bash
streamlit run app.py
```
3. The app should open automatically in your browser.

## Project structure

```
app.py                  the Streamlit app (boarding → the night → your fate)
story.py                timeline of the night, lifeboat data, personalised narration
graphics.py             hand-drawn SVG ship, gauge, crowd and boarding pass
models/train_model.py   trains and saves the model
models/titanic_survival_model.pkl, models/model_card.json
models/model_building.ipynb   original exploration notebook
Res/train.csv           Kaggle Titanic training data
.streamlit/config.toml  dark "night at sea" theme
```

---

Obviously this project is limited: real-life scenarios vary vastly and go way beyond the scope of this project.
But still, it was fun making this, and I hope you find it as interesting.

Cheers!
