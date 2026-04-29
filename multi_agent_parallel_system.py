import streamlit as st
import openai
import time
from concurrent.futures import ThreadPoolExecutor

openai.api_key = "YOUR_OPENAI_API_KEY"

# ================= Agent Class =================
class Agent:
    def __init__(self, name, role):
        self.name = name
        self.role = role

    def work(self, task, input_from_prev=""):
        prompt = f"""You are {self.role}.
Task: {task}
Upstream input: {input_from_prev}
Please generate detailed output."""
        start_time = time.time()
        response = openai.ChatCompletion.create(
            model="gpt-4",
            messages=[{"role": "user", "content": prompt}],
            max_tokens=500
        )
        end_time = time.time()
        result_text = response['choices'][0]['message']['content']
        word_count = len(result_text.split())
        quality_score = min(10, max(1, word_count / 50))
        return {
            "result": result_text,
            "time": round(end_time - start_time, 2),
            "quality_score": round(quality_score, 1)
        }

# ================= AgentManager Class =================
class AgentManager:
    def __init__(self, agents):
        self.agents = agents

    def run_parallel(self, tasks):
        results = []
        def agent_task(agent, task):
            return {"agent": agent.name, "task": task, **agent.work(task)}
        from concurrent.futures import ThreadPoolExecutor
        with ThreadPoolExecutor(max_workers=len(self.agents)) as executor:
            futures = [executor.submit(agent_task, a, t) for a, t in zip(self.agents, tasks)]
            for f in futures:
                results.append(f.result())
        return results

# ================= Streamlit Frontend =================
st.title("Multi-Agent Parallel Collaboration Platform")
st.write("Features: multi-agent parallel work, time and quality metrics, scalable.")

agent_input = st.text_area(
    "Define Agents (format: Name|Role, one per line)",
    "Collector|Information Collection Expert\nAnalyzer|Data Analysis Expert\nReporter|Report Generation Expert"
)

tasks_input = st.text_area(
    "Input tasks (one per line, number must match agents)",
    "Collect AI applications in education\nAnalyze collected cases\nGenerate full report with recommendations"
)

if st.button("Run Collaboration"):
    agent_lines = [line.strip() for line in agent_input.split('\n') if line.strip()]
    task_lines = [line.strip() for line in tasks_input.split('\n') if line.strip()]

    if len(agent_lines) != len(task_lines):
        st.warning("Number of agents must match number of tasks")
    else:
        agents = []
        for line in agent_lines:
            name, role = line.split("|")
            agents.append(Agent(name.strip(), role.strip()))
        manager = AgentManager(agents)
        results = manager.run_parallel(task_lines)

        st.subheader("Task Results:")
        for r in results:
            st.markdown(f"**Agent:** {r['agent']}")
            st.markdown(f"**Task:** {r['task']}")
            st.markdown(f"**Time:** {r['time']} seconds")
            st.markdown(f"**Quality Score:** {r['quality_score']}/10")
            st.markdown(f"**Result:** {r['result']}")
            st.write("---")

        try:
            import pandas as pd
            import altair as alt
            df = pd.DataFrame(results)
            st.subheader("Task Overview")
            chart = alt.Chart(df).mark_bar().encode(
                x='agent',
                y='time',
                color='quality_score',
                tooltip=['task', 'time', 'quality_score']
            )
            st.altair_chart(chart, use_container_width=True)
        except ImportError:
            st.info("Install pandas and altair to see charts: pip install pandas altair")
