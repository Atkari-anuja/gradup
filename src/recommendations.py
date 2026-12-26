"""Rule-based study advice from a student's score and latest answers.

These are general study suggestions, not causal effects estimated by the model.
"""


def recommend(score: float, inputs: dict) -> list:
    """Return (title, advice) pairs relevant to the inputs."""
    tips = []
    daily, days = inputs["daily_hours"], inputs["study_days"]
    if score >= 8:
        tips.append(("Keep your rhythm", f"You reported {daily:g} h a day on {days} days a week. "
                     "Protect that routine, and add a short weekly review of older topics."))
        tips.append(("Stretch your practice", "Try one timed mixed-topic set each week and keep "
                     "a list of mistakes to revisit."))
    elif daily < 1.5 or days < 4:
        tips.append(("Build a study schedule", f"You reported {daily:g} h a day on {days} days. "
                     "Start with five 45-minute sessions a week at a fixed time, then adjust."))
    else:
        tips.append(("Make study time active", "Split each session into recall from memory, "
                     "worked problems, then checking what went wrong."))
    if inputs["revision_days"] < 3:
        tips.append(("Revise more often", "Revisit each topic after one day, three days and one "
                     "week. Aim for at least three revision days a week."))
    if inputs["practice_tests"] == "no":
        tips.append(("Test yourself", "Do one past or practice paper every week to find gaps."))
    if inputs["absences"] >= 6:
        tips.append(("Catch up on missed classes", f"With {inputs['absences']} absences, list the "
                     "topics you missed and ask a teacher or classmate to go through them."))
    if inputs["failures"] > 0:
        tips.append(("Close earlier gaps", "Pick the basics from the class you found hardest and "
                     "practise them for 20 minutes, twice a week."))
    if score < 7 and inputs["schoolsup"] == "no" and inputs["paid"] == "no":
        tips.append(("Ask for support", "Ask your teacher about extra help, a study group or "
                     "peer tutoring."))
    if inputs["sleep_hours"] < 7:
        tips.append(("Protect your sleep", f"You reported {inputs['sleep_hours']:g} hours. "
                     "A regular bedtime helps you concentrate."))
    if inputs["goout"] >= 4 or inputs["freetime"] >= 4:
        tips.append(("Plan study before free time", "Book study sessions first, then enjoy the "
                     "rest of your time without guilt."))
    if max(inputs["Dalc"], inputs["Walc"]) >= 4:
        tips.append(("Look after yourself", "You reported frequent alcohol use. Consider talking "
                     "to a school counsellor or an adult you trust."))
    if inputs["health"] <= 2:
        tips.append(("Health comes first", "Speak to a doctor or counsellor, and use shorter "
                     "study sessions while you recover."))
    if score >= 8:
        tips.append(("Stay balanced", "Keep breaks, exercise and time with people in your week "
                     "so the routine lasts."))
    return tips


def recommend_student(score: float, inputs: dict) -> list:
    """Suggestions for the student form. Not estimates of cause and effect."""
    tips = []
    weekly = inputs["daily_hours"] * inputs["study_days"]
    if weekly < 8:
        tips.append(("📅 Plan your week", f"You reported about {weekly:g} study hours a week. "
                     "Try five 60-90 minute sessions at fixed times."))
    if inputs["study_days"] < 4:
        tips.append(("🔁 Study more often", "Spread your work over at least four days."))
    if inputs["sleep_hours"] < 7:
        tips.append(("😴 Steady your sleep", "Aim for a regular bedtime and 8 hours or so."))
    if inputs["practice_tests"] < 2:
        tips.append(("📝 Take mock tests", "Try one timed mock a week and review each mistake."))
    if inputs["revisions"] < 3:
        tips.append(("📚 Make a revision timetable",
                     "Revisit topics after 1 day, 3 days and 1 week."))
    if inputs["exercise"] in ("Never", "1-2 days a week"):
        tips.append(("🏃 Move a little", "Add a 20-30 minute walk or sport on a few days."))
    if score < inputs["target_goal"]:
        tips.append(("🎯 Close the gap", f"You are {inputs['target_goal'] - score:.1f} points "
                     "from your target. Pick your two weakest topics for this week."))
    if not tips or score >= 8:
        tips.append(("🌟 Stay consistent", "Keep your routine, mix in harder questions and "
                     "review older topics weekly."))
    return tips
