import tkinter as tk
from tkinter import filedialog, messagebox, scrolledtext
import pandas as pd
import pyttsx3
import speech_recognition as sr
import fitz
import time
import random
import threading
import os
from tkinter.ttk import Progressbar
from PIL import Image, ImageTk
import google.generativeai as genai
import json

#gloabl declarations
TOTAL_QUESTIONS = 3
resume_filename = ""
answer_log = []
username = ""
answer = ""

engine = pyttsx3.init()
engine.setProperty('rate', 150)

genai.configure(api_key="AIzaSyA7KDDQW-um1aWhzBxyd3dzmv66L-33FqE") #Sumit mittu API Key generated through https://aistudio.google.com/apikey
model = genai.GenerativeModel("gemini-2.0-flash")

def generate(prompt):
  response = model.generate_content(prompt)
  return response.text

def speak(text):
    engine.say(text)
    engine.runAndWait()

def listen_and_process(timeout=5, phrase_time_limit=60):
    global answer
    recognizer = sr.Recognizer()
    with sr.Microphone() as source:
            speak("Speak your answer now and say STOP to stop recording")
            recognizer.energy_threshold = 1000  # Adjust based on your environment
            recognizer.dynamic_energy_threshold = True  # Enable dynamic energy thresholding
            # recognizer.adjust_for_ambient_noise(source, duration=1) # Adjust for ambient noise to improve recognition accuracy
            try:
                part_number = 1
                while True:
                    # audio = recognizer.listen(source, timeout=timeout, phrase_time_limit=phrase_time_limit)
                    # audio = recognizer.listen(source)
                    # answer = recognizer.recognize_tensorflow(audio).lower()
                    global status_label
                    status_label.config(text=f"Listening to part {part_number} of your answer. Say 'stop' to finish recording.")
                    audio = recognizer.record(source, duration=10)
                    status_label.config(text="Processing your answer...")
                    # Use Google Speech Recognition to convert audio to text
                    answer += recognizer.recognize_google(audio).lower() +" "
                    # Save audio to a WAV file
                    time_t = time.strftime("%Y%m%d_%H%M%S", time.localtime())
                    audio_filename=f"recorded_answer{time_t}.wav"
                    with open(audio_filename, "wb") as f:
                        f.write(audio.get_wav_data())
                    print(f"Audio recorded and saved as {audio_filename}.")
                    if "stop" in answer:
                            # Remove everything after "stop" in the answer string
                            stop_index = answer.find("stop")
                            if stop_index != -1:
                                answer = answer[:stop_index].strip()
                            break
                    part_number += 1
                status_label.config(text="")        
                speak("Thank you")
            except Exception as e:
                print(f"Speech recognition error: {e}")
                answer = "<no answer recorded>"
                speak("I could not record or process your answer.")

def extract_domains(text):
    skills = {
        "PYTHON": ["python", "django", "flask", "pandas", "numpy", "api", "scripting"],
        "JAVA": ["java"],
        "DSA": ["data structures", "algorithms", "dsa"],
        "C": ["c ","c programming", "c language", "c++"],
        "C#": ["c#", "c sharp", "dotnet", ".net"],
        "C++": ["c++"],
        "AI/ML": ["artificial intelligence", "machine learning", "ai", "ml", "tensorflow", "pytorch", "scikit-learn", "nlp", "computer vision", "deep learning"],
        "Cyber Security": ["cyber security", "information security", "network security", "penetration testing", "ethical hacking", "security"],   
        "Data Analysis": ["data analysis", "sql", "tableau", "power bi", "excel", "statistics", "visualization", "data science", "big data", "hadoop", "spark", "data analytics"],
        "Web Development": ["web development", "html", "css", "javascript", "react", "angular", "vue", "node.js", "frontend", "backend"],
        "Cloud Computing": ["aws", "azure", "gcp", "docker", "kubernetes", "cloud services", "devops"],
        "DevOps": ["devops", "docker", "kubernetes", "ci/cd", "jenkins", "ansible", "terraform", "cloud computing"],
        "Software Engineering": ["software engineering", "software design", "design patterns", "version control", "git"],
        "JAVA": ["java", "spring", "hibernate", "maven", "jvm"],
        "DBMS": ["database", "sql", "nosql", "mongodb", "postgresql", "mysql", "oracle","relational database", "database management", "dbms", "sql server", "ms sql"],
        "OS": ["operating system", "os", "linux", "unix", "windows", "macos"],
        "Networking": ["networking", "tcp/ip", "http", "dns", "network protocols", "routing", "switching"],
        "Automation": ["automation", "scripting", "ci/cd", "jenkins", "ansible", "terraform"],
        "Mobile Development": ["android", "ios", "flutter", "react native", "mobile apps", "kotlin", "swift"],
        "Game Development": ["game development", "unity", "unreal engine", "cocos2d", "game design", "gamification"],
        "Blockchain": ["blockchain", "cryptocurrency", "smart contracts", "ethereum", "solidity", "decentralized applications"],
        "UI/UX": ["ui design", "ux design", "user interface", "user experience", "wireframing", "prototyping", "adobe xd", "figma"],
        "Testing": ["testing", "qa", "quality assurance", "unit testing", "integration testing", "selenium", "test automation"],
        "Project Management": ["project management", "agile", "scrum", "kanban", "waterfall", "project planning", "risk management","pmp", "project management professional", "pmp certification", "project management"],
        "Soft Skills": ["communication", "teamwork", "leadership", "problem solving", "time management", "adaptability", "critical thinking"]
    }
    found = []
    text = text.lower()
    for domain, keys in skills.items():
        if any(k in text for k in keys):
            found.append(domain)
    return found

def read_resume(path):
    global resume_filename
    try:
        resume_filename = os.path.splitext(os.path.basename(path))[0]
        if path.endswith(".pdf"):
            text = ""
            doc = fitz.open(path)
            for page in doc:
                text += page.get_text()
            doc.close()
            print("text from pdf is :"+text)
            return text
        elif path.endswith(".txt"):
            with open(path, "r", encoding="utf-8", errors="ignore") as f:
                text = f.read()
            print("text from txt is :"+text)
            return text
        else:
            messagebox.showerror("File Error", "Unsupported file format. Please upload a PDF or TXT file.")
            return ""
    except Exception as e:
        messagebox.showerror("File Error", f"Error reading file: {str(e)}")
        return ""

def upload_resume():
    global selected_domains
    global username
    global user_label
    file_path = filedialog.askopenfilename(filetypes=[("PDF files", "*.pdf"), ("Text files", "*.txt")])
    if file_path:
        resume_text = read_resume(file_path)
        if( not resume_text):
            messagebox.showerror("File Error", "Failed to read the resume file. Please try again.")
            return
        username = generate("Extract the person name from following content:\n " + resume_text+". if no name is found, return 'I could not identify your name from the CV'")
        # print("Identified: "+username)
        if username == 'I could not identify your name from the CV':
            speak("Hey! I was unable to identify your name from the CV!")
            user_label.config(text="Welcome!")
        else:
            speak(f"Welcome {username} Hope you are doing great! I am your virtual interviewer.")
            user_label.config(text=f"Welcome {username}!")
        # messagebox.showinfo("Resume Uploaded", f"Resume '{resume_filename}' uploaded successfully! for '{username}'")
        selected_domains = extract_domains(resume_text)
        domain_label.config(text=f"Detected Domains: {', '.join(selected_domains)}")
        instructions = (
            "I could understand from your resume that you have the knowledge of "
            f"{', '.join(selected_domains)}"
            ", Click on START INTERVIEW button to begin the interview "
        )
        speak(instructions)
        btnStart.config(state=tk.NORMAL)

def generate_feedback(score_dict, asked_dict):
    feedback = []
    for domain in score_dict:
        if asked_dict[domain] == 0:
            continue
        accuracy = score_dict[domain] / asked_dict[domain]
        if accuracy >= 0.8:
            fb = f"{domain}: Excellent understanding. Keep it up!"
        elif accuracy >= 0.5:
            fb = f"{domain}: Fair understanding. Revise the core concepts."
        else:
            fb = f"{domain}: Needs significant improvement. Consider guided tutorials or courses."
        feedback.append(f"{fb}")
    return feedback

def run_interview():
    global answer_log, answer
    answer_log = []

    df['Domain'] = df['Domain'].astype(str).str.strip().str.upper()
    all_questions = []
    for domain in selected_domains:
        subset = df[df['Domain'] == domain]
        all_questions.extend(subset.sample(n=min(3, len(subset))).to_dict('records'))

    if not all_questions:
        messagebox.showinfo("Info", "No questions found for the detected domains.")
        return

    random.shuffle(all_questions)
    answers_box.delete(1.0, tk.END)

    total = min(TOTAL_QUESTIONS, len(all_questions))
    scored = {domain: 0 for domain in selected_domains}
    asked = {domain: 0 for domain in selected_domains}

    for i, q in enumerate(all_questions[:total]):
        domain = q.get("Domain", "UNKNOWN").upper()
        question = q.get("Question", "No question provided.")
        keywords = [str(q.get(col, "")).lower() for col in ['Keyword1', 'Keyword2', 'Keyword3', 'Keyword4']
                    if col in df.columns and pd.notna(q.get(col))]

        question_label.config(text=f"Q{i+1}: {question}")
        question_counter.config(text=f"Question {i+1} of {total}")
        answers_box.insert(tk.END, f"\n\nQ{i+1}: {question}\n")
        answers_box.yview(tk.END)
        speak(question)

        answer =""
        listen_and_process()
        if not answer or answer == "<no answer recorded>":
            score = "Answer not recorded - Score: 0/5"
            points = 0
        else:
            #prompt = f"Evaluate the following answer to the question: {question} and provide a score between 0 and 5. The answer is: {answer}"
            prompt = f"""
                You are an expert interviewer. Your task is to critically assess how well a given 'Answer' addresses a specific 'Question'.

                Evaluate the 'Answer' and provide a score between 0 and 5 based on the following criteria:
                1.  *Accuracy:* Is the information in the answer factually correct?
                2.  *Completeness:* Does the answer fully address all aspects of the question? Are there any significant omissions?
                3.  *Clarity:* Is the answer easy to understand, well-structured, and free of ambiguity?
                4.  *Conciseness:* Is the answer to the point without unnecessary jargon or verbosity?
                5.  *Relevance:* Does the answer directly address the question, or does it stray off-topic?

                Provide a concise overall rating out of 5 stars (e.g., "Rating: 4/5 stars") and a brief, constructive explanation for your rating, highlighting strengths and areas for improvement.
                Rating should be 0 if the answer merely repeats the question. 
                The Question is : {question}. 
                The Answer is: {answer}.
                """
            score = generate(prompt)
            answers_box.insert(tk.END, f"Ans {i+1}: {answer} ")
            prompt = "Extract the numeric score from  this text: '"+score + "' and present it form of a number between 0 and 5. If no score is found, return 0."
            points = generate(prompt)
            points = int(points) if points.isdigit() else int(points.split("/")[0]) if points else 0

        if points < 0 or points > 5:
            points = 0
        print(f"Your POINTS for this question is: {points} out of 5")
        answers_box.insert(tk.END, '★'*points)
        answers_box.insert(tk.END, '☆'*(5-points))
        
        answers_box.yview(tk.END)

        scored[domain] += points
        asked[domain] += 5

        answer_log.append({
            "Question No": i+1,
            "Domain": domain,
            "Question": question,
            "Answer": answer,
            "Keywords": ", ".join(keywords),
            "Correct": points,
            "Feedback": score,
            "Time:": time.strftime("%Y-%m-%d %H:%M:%S") 
        })

    result = "Interview Completed!\n\n"
    speak("Interview Completed! Here are your results:")
    for domain in selected_domains:
        if asked[domain] > 0:
            stars = int((scored[domain] / asked[domain]) * 5)
            result += f"{domain}: {'★' * stars}{'☆' * (5 - stars)}\n"

    feedback = generate_feedback(scored, asked)
    feedback_text = "\n".join(feedback)
    messagebox.showinfo("Result", result + "\n\nFeedback:\n" + feedback_text)

    result_df = pd.DataFrame(answer_log)
    result_df.to_csv(f"{resume_filename}_interview_log.csv", index=False, mode='a') # mode append
    # Save to txt file
    report_filename = f"{resume_filename}_interview_report.txt" #_{time.strftime("%Y%m%d_%H%M%S")}.txt" 
    with open(report_filename, "a") as ff:
        ff.write(f"=======================================================================\n")
        ff.write(f"                    SKILL SAGE | INTERVIEW REPORT\n")
        ff.write(f"=======================================================================\n")
        ff.write(f"Candidate Name:   {username}\n")
        ff.write(f"Resume File:      {resume_filename}\n")
        ff.write(f"Interview Date:   {time.strftime('%Y-%m-%d %H:%M:%S')}\n")
        ff.write(f"=======================================================================\n")
        ff.write(f"                         INTERVIEW SUMMARY\n")
        text_result = result.replace('★', '*').replace('☆', '_')
        ff.write(f"Result:           {text_result}\n")
        ff.write(f"Feedback:         {feedback_text}\n")
        ff.write(f"=======================================================================\n")
        ff.write(f"                   QUESTION WISE DETAILED REPORT\n")
        ff.write(f"=======================================================================\n")
        # ff.write(result_df.to_string(index=False))
        for entry in answer_log:
            # ff.write(json.dumps(entry) + "\n")
            for key, value in entry.items():
                ff.write(f"{str.upper(key)}: {value}\n")  # Write each attribute on a new line
            ff.write("\n\n-------------\n")  # Separator between entries
        ff.write("============================= *END OF REPORT* =========================")
    ff.close()
    speak("Thank you for participating in the interview. Your results and feedback have been saved.")
    messagebox.showinfo("Interview Completed", f"Your interview results and feedback have been saved to {report_filename}.\n\nThank you for participating!")    

def start_interview():
    if not selected_domains:
        messagebox.showwarning("Warning", "Upload resume and detect skill domains first.")
        return
    btnStart.enable = False
    instructions = (
        f"During this interview, I will ask you {TOTAL_QUESTIONS} questions one by one related to domains identified from your CV,  "
        "Please answer them to the best of your ability,  "
        "After hearing your answer, I will evaluate it, provide you with a feedback score and ask next question,   "
        "Happy interviewing!"
    )
    speak(instructions)
    threading.Thread(target=run_interview).start()



# GUI Setup
window = tk.Tk()
window.title("Skill Sage")
window.geometry("750x700")
window.config(bg="#e6f7ff")

try:
    from PIL import Image, ImageTk
    avatar_img = Image.open("logoSkillSage.jpg").resize((160, 110))
    avatar_photo = ImageTk.PhotoImage(avatar_img)
    tk.Label(window, image=avatar_photo, bg="#e6f7ff").pack()
except:
    tk.Label(window, text="SkillSage", font=("Arial", 16, "bold"), bg="#7b7c7c").pack(pady=2)

tk.Button(window, text="Upload Resume", command=upload_resume, font=("Arial", 10), bg="#4CAF50", fg="white").pack(pady=5)

user_label = tk.Label(window, text="<user>", font=("Arial", 10), bg="#e6f7ff", wraplength=200)
user_label.pack(pady=2, fill="x")
domain_label = tk.Label(window, text="Detected Domains: ", font=("Arial", 10), bg="#e6f7ff", wraplength=500)
domain_label.pack(pady=2, fill="x")

btnStart = tk.Button(window, text="Click here to Start Interview", command=start_interview, font=("Arial", 10), bg="#2196F3", fg="white")
btnStart.config(state=tk.DISABLED)  # Initially disabled
btnStart.pack(pady=2)

question_counter = tk.Label(window, text="", font=("Arial", 12, "bold"), bg="#e6f7ff")
question_label = tk.Label(window, text="", wraplength=500, font=("Arial", 10, "italic"), bg="#e6f7ff")
question_label.pack(pady=2)

status_label = tk.Label(window, text="", bg="#e6f7ff", width=100)
status_label.pack(pady=2)

answers_box = scrolledtext.ScrolledText(window, wrap=tk.WORD, width=120, height=20, font=("Arial", 10))
answers_box.pack(padx=2, pady=2)

try:
    df = pd.read_excel("QUES1.1.xlsx")
except Exception as e:
    messagebox.showerror("Excel Error", str(e))
    df = pd.DataFrame(columns=["Domain", "Question"])

selected_domains = []

window.mainloop()