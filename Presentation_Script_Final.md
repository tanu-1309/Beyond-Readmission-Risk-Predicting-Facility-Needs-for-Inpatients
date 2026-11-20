# Final presentation script

Deck: `Phase_II_Final_Presentation_v2.pptx`. Say it in your own words. **Check your time limit.** Who presents what is only a suggestion.

## 1. Title (Venu)

Hello, we are Group 3. Our project is about patients in hospital. We ask one simple question: when this patient leaves hospital, will they go home, or will they need after care in a facility first?

## 2. About the project (Venu)

Here is a simple example. Mrs. Thomas is not a real patient, we made her up. She is 85. She falls at home and comes to the emergency room. After a few days the doctors say she can leave. But she cannot manage at home yet, and no after care place has been arranged. So she stays in a hospital bed and waits. If someone had started looking on day one, she might not have waited. Our website helps staff notice patients like her on the first day.

## 3. What we learned in Phase I (Venu)

In Phase I our question was: which patients will come back to hospital within thirty days? We copied the method of a published study and tested it ourselves. We learned three things. Different models gave almost the same results. A high accuracy score can fool you, because the model hardly flagged anyone. And changing the warning level changed who was flagged much more than changing the model.

## 4. Why Phase II follows from Phase I (Venu)

Why did our question change? In Phase I we asked who will come back within thirty days. That was hard to predict. It also used information from the whole hospital stay, so the answer came when the patient was already leaving. And a warning did not tell staff what to do. So in Phase II we ask: on the day of admission, who will need after care in a facility? Think of Mrs. Thomas. Saying she might come back one day does not give the care team a clear job. Saying she will probably need after care does: start looking for a place today. The patients, the kind of data and the goal of safer discharge stay the same.

## 5. Our solution (Tanusree)

Our system does four things. It predicts the chance that a patient will need after care in a facility. It explains why. It puts today's patients in order, highest chance first. And it helps the team plan the next steps. For Mrs. Thomas, the care team would see a high chance on day one and could start planning straight away.

## 6. The AI behind it (Tanusree)

The AI is a program that learned from many past patients where we already knew what happened. We tried three kinds and chose XGBoost. It builds many small decision trees, and each new tree tries to fix the mistakes of the earlier ones. Calibration checks that the percentages are honest: out of many patients given 70 percent, about 70 in 100 should really need a facility. SHAP tells us which facts pushed the chance up or down. The suggested appointments are simple rules, not AI.

## 7. System architecture (Tanusree)

This is how the parts connect. A staff member uses web pages in a browser. The pages send the patient's details to our server. The server checks the sign in and the details, prepares the data, and asks the model. The result and the reasons go back to the screen. The database keeps the team's plans and bookings. The bottom row shows training, which we did once. The server just loads the saved model.

## 8. Workflow: from admission to plan (Tanusree)

Here are the steps for one patient. Sign in. Add the patient. The server checks the details. The model gives a chance and the reasons. Patients on the list are sorted. Then the team arranges the next steps and marks them done. For Mrs. Thomas that means telling a case manager, asking a therapist to check what she can do, and finding out who can help her at home.

## 9. Technologies we used (Arya)

These are our tools. Python runs the model and the server. JavaScript runs the web pages. scikit-learn and XGBoost do the machine learning, and SHAP gives the reasons. Flask is the server, and SQLite is a small database kept in one file. All of them are free.

## 10. Data and security (Arya)

We used public hospital records with names removed. The patients in them had diabetes. The main set is from 130 hospitals in the United States and is old, so we also checked on newer records from New York. For safety, every person has their own sign in, passwords are scrambled before they are saved, and an account locks after too many wrong tries. It is still a student project, so real patient information should not go into it.

## 11. The website (Arya)

This is our website. The home page shows who needs attention today. The worklist puts patients in order. The predict page checks one patient. There is also a page for practice appointments and a page showing how well the model works.

## 12. Live demonstration (Arya)

Now the live demo. First I choose the older emergency example. It is like Mrs. Thomas: 85 years old, came through emergency, with an injury. The website shows about 77 percent, which is high. The average patient is 22 percent. Under Why we can see the reasons, and below that the suggested next step. Next I type patient number 78538998 and click Find patient. Then I open the worklist, open that patient and arrange one step.

## 13. Compared with simpler methods (Riyaz)

Is our model better than a simple rule? The score in this table shows how well a method puts patients in the right order. Half is guessing and one is perfect. Using age alone gets 0.70. Our model gets 0.78. In everyday words: if staff can only plan for 30 out of 300 patients, our list reaches about 28 of every 100 who need a facility. Picking the oldest reaches 20.

## 14. What each part adds (Riyaz)

Which information helps? We added it a little at a time. Basic admission details give 0.73. Earlier hospital visits give a small gain. Adding the diagnosis gives the biggest gain, up to 0.78. The diagnosis in this data is recorded for the whole stay, so on the first day the real score may be a bit lower.

## 15. Examples it got right and wrong (Riyaz)

The model is not always right. Here are four real test cases. It correctly flagged a very old patient and correctly left out a middle aged one. It missed a younger patient who did need a facility. And it raised a false alarm for an older patient who went home. The main reason is that it leans a lot on age, and it knows nothing about walking ability or family help.

## 16. Strengths and limitations (Riyaz)

What is good: it works from start to finish, explains each answer, and finds more of the right patients than using age alone. Now the limits, first about the results and data. The gain is modest. Some groups of patients are missed more often. The data is old and only covers patients with diabetes. And the system does not know about the patient's home or family. Next, the technical limits. It runs on one computer, so it is not built for many users. It is not connected to hospital record systems. Appointments are for practice only, so nobody is contacted. And it has had no security audit, so no real patient data should go into it.

## 17. Responsible AI (Rohith)

We also thought about using AI responsibly. We checked different groups of people for unfair results. We used records without names. Every result shows its reasons. Most important, a person makes the decision. A low score must never be used to refuse someone help.

## 18. Computers, cost and growth (Rohith)

It is cheap to run. An ordinary laptop is enough. Training takes about a second and a half, and one prediction takes a few thousandths of a second. For a real hospital we would need a stronger server and database, and a link to the hospital's records.

## 19. What comes next (Rohith)

Next we would use newer and richer data, make the results fairer between groups, test it with real discharge planners and add stronger security.

## 20. Thank you (Rohith)

To sum up. The system works from start to finish. If staff can plan for 30 of 300 patients, it reaches about 28 of every 100 who need a facility, compared with 20 by age. The gain is modest, and some groups are missed more often. The table shows each member's role. For someone like Mrs. Thomas, we want planning to start on day one. We have not yet tested whether it shortens real waiting times. Thank you. Any questions?

## If you are asked

**Why did you change the question from Phase I?** Readmission was hard to predict, the answer came late and it gave staff no clear action. Needing a facility is something staff can start arranging on day one.

**Is Phase II still connected to Phase I?** Yes. Same kind of patients and records, same patient split, and the same goal of safer discharge. Our Phase I limitations shaped the new design.

**Is 78 percent your accuracy?** No. 0.78 is a ranking score: how often a patient who needed a facility is scored above one who went home.

**Why XGBoost if random forest is about the same?** They are nearly tied. XGBoost was slightly ahead on a second measure and works well with SHAP.

**Can a hospital use it today?** No. It needs newer local data, testing with real staff, a security review and approval.

**Which groups are missed more often?** Mainly younger patients, African American patients and men, and Hispanic patients in the New York check.

**How would you handle many users?** Move to a production server and a larger database with backups.

**Why is it not connected to hospital systems?** It is a student prototype. A real connection needs the hospital's permission and approval.

**Is the website secure?** It has sign in, hashed passwords and lockout, but no outside security audit.

## Team contributions (each person fills in their own)
* Tanusree: _to confirm_
* Venu: _to confirm_
* Riyaz: _to confirm_
* Rohith: _to confirm_
* Arya: _to confirm_
