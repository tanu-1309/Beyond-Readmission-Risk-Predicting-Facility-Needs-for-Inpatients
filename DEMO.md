# Live demo guide (about 2 minutes)

## Before class
The first time, the website asks you to create the administrator account. Sign in before the audience is watching. `demo_check.py` asks for your user name and password.

Open PowerShell in the project folder and start the app. Leave this window open. The first start takes up to a minute.
```powershell
python code/postacute/app.py
```
In a second window, check everything. It must end with `READY TO PRESENT`.
```powershell
python code/postacute/demo_check.py
```
Open http://localhost:8502, zoom the browser so the back of the room can read it, and open the Worklist once so it is already loaded. Download "CSV template" once and keep the file handy. The app runs on your laptop and needs no internet.

## During the demo
| Step | Do | Say |
|---|---|---|
| 1. Input | **Predict**, click "Younger, planned visit" | "A 45-year-old, planned admission: about 3%." |
| 2. Processing | Click "Older, emergency" | "The same features go through the trained model: 77%." |
| 3. Output | Point at the reasons and next step | "It says why, and what to do first." |
| 4. Interact | Drag the age slider | "The result follows the input." |
| 5. Whole day | **Worklist**, move the capacity slider | "300 patients scored; this is who to start with." |
| 6. One patient | Click the top row | "Reasons and early steps for this patient." |
| 7. Own data | **Upload CSV**, choose the template file | "A hospital can load its own list." |

## If something fails
Stay on slide 11. It shows the same input, processing and output as a screenshot.
