# Autonomous UAV Trajectory Correction & Cross-Track Error (XTE) Controller via Fuzzy Logic

An open-loop autonomous flight guidance and decision-making module built with Python and `scikit-fuzzy`. This project implements a 3-input Mamdani Fuzzy Inference System (FIS) to evaluate real-world quadcopter flight telemetry and generate continuous, human-like yaw/steering correction commands to maintain a virtual waypoint trajectory.

---

## 📌 Project Overview & Architecture

Traditional autopilot controllers relying on crisp `if-else` thresholds often suffer from chattering and abrupt actuator commands near boundary limits. By utilizing **Fuzzy Logic**, this decision engine smoothly interpolates between multiple overlapping flight states, producing continuous control outputs via **Centroid Defuzzification**.

### Pipeline Workflow

1. **Data Exploration & Kinematics (`01_data_exploration_and_prep.py`):**
   - Filters raw DJI drone telemetry (`db/fin.csv`, 983 rows) to isolate the outbound flight phase (659 time steps, 65.80 seconds).
   - Projects GPS coordinates (`Latitude`, `Longitude`) onto a 2D Local Tangent Plane (ENU) in meters.
   - Computes signed **Cross-Track Error (`xte`)** and **Heading Error (`heading_error`)** relative to the virtual straight-line path (`WP1` to `WP2`).
2. **Mamdani Fuzzy Decision Engine (`02_fuzzy_controller.py`):**
   - **Inputs:** `xte` ($[-4.5\text{ m}, +4.5\text{ m}]$), `heading_error` ($[-60^\circ, +60^\circ]$), and horizontal speed `hiz` ($[0.0\text{ m/s}, 3.2\text{ m/s}]$).
   - **Output:** Autonomous steering/yaw command (`komut` $\in [-100, +100]$).
   - **Rule Base:** 17 aviation-inspired fuzzy rules balancing positional drift against nose orientation and inertial speed.
3. **Simulation Visualization (`03_visualize_demo.py`):**
   - Generates high-resolution membership function plots, 2D trajectory response maps, and statistical action distributions.

---

## 🛠️ Engineering Design & Scope Decisions

### Why Pitch and Roll Are Excluded

- **Pitch (Longitudinal Axis):** Governs vertical altitude dynamics. Since this guidance module operates strictly on a 2D horizontal plane to minimize Cross-Track Error (`xte`), incorporating Pitch would increase the rule base dimensionality by 3x–4x (rule explosion) without contributing to lateral path tracking.
- **Roll (Lateral Axis):** Primarily utilized by fixed-wing aircraft to execute coordinated turns. Because the telemetry dataset (`fin.csv`) belongs to a multi-rotor **quadcopter**, horizontal heading alignment and directional changes are directly actuated around the **Yaw** axis.

---

## 📊 Membership Functions & Simulation Results

### 1. Fuzzy Membership Functions

Trapezoidal (`trapmf`) functions are applied at the extreme boundaries to maintain full saturation ($\mu = 1.0$) under high-risk deviations, while triangular (`trimf`) functions ensure smooth linear transitions around the nominal flight corridor ($\pm 0.35\text{ m}$).

![Membership Functions](plots/01_membership_functions.png)

### 2. 2D Flight Trajectory & Time-Series Response

The map below illustrates the actual quadcopter flight path against the virtual ideal waypoint line (`WP1` $\rightarrow$ `WP2`), color-coded by the real-time output of the fuzzy controller.

![Flight Simulation Demo](plots/02_flight_simulation_demo.png)

### 3. Open-Loop Decision Distribution & Key Analytical Findings

Across 659 simulation steps, the controller generated the following command distribution:

![Decision Distribution](plots/03_decision_distribution.png)

#### Technical Analysis of the Left-Turn Bias (%55.2 Soft Left, %27.3 Hard Left)

1. **Crabbing Angle / Heading Bias (`heading_error`):** Telemetry analysis revealed that the drone maintained a constant nose orientation between $+42.5^\circ$ and $+45.0^\circ$ to the right of the ideal path bearing ($142.27^\circ$) throughout the entire flight. Consequently, `heading_error` remained locked inside the `burun_sag` (Nose Right) membership set across 100% of the steps. Even when positional error was near zero (`xte` $\approx 0$), **Rule 09** (_IF on-track AND nose-right THEN soft-left_) continuously applied corrective left-turn pressure to align the airframe with the trajectory.
2. **Rightward Positional Drift (`xte > 0`):** During major segments of the flight, the UAV drifted to the right of the reference line (peaking at $+3.95\text{ m}$). When simultaneous rightward drift and rightward nose orientation occurred, **Rule 11** and **Rule 15** triggered aggressive `Hard Left` corrections (%27.3).
3. **Open-Loop Steady-State Offset:** Because this evaluation is conducted on a static, recorded flight log (**open-loop validation**), the controller's commands do not physically feed back into the drone's actuators. In a **closed-loop** flight control environment, the initial `Hard Left` command would rotate the UAV's heading back toward $0^\circ$ error, naturally centering the command distribution around `Go Straight`.

---

## 🚀 Installation & Usage

1. **Clone the repository and set up a virtual environment:**

   ```bash
   git clone https://github.com/yourusername/uav-fuzzy-xte-controller.git
   cd uav-fuzzy-xte-controller
   python3 -m venv venv
   source venv/bin/activate  # On Windows: venv\Scripts\activate
   ```

2. **Install dependencies:**

   ```bash
   pip install numpy pandas matplotlib scikit-fuzzy scipy networkx
   ```

3. **Run the pipeline sequentially:**
   ```bash
   python3 01_data_exploration_and_prep.py
   python3 02_fuzzy_controller.py
   python3 03_visualize_demo.py
   ```
   _Execution logs are automatically exported to `logs/`, processed datasets to `db/`, and high-DPI plots to `plots/`._

---

## 📂 Repository Structure

```text
├── db/
│   ├── fin.csv                  # Raw DJI telemetry dataset (Kaggle)
│   ├── processed_flight.csv     # Filtered 2D kinematics (x, y, xte, heading_error, speed)
│   └── fuzzy_results.csv        # Simulation outputs & defuzzified control commands
├── logs/
│   ├── 01_data_prep_log.txt     # Data preprocessing & statistical summary report
│   ├── 02_fuzzy_engine_log.txt  # Rule base & command distribution log
│   └── 03_visualization_log.txt # Plot generation log
├── plots/
│   ├── 01_membership_functions.png
│   ├── 02_flight_simulation_demo.png
│   └── 03_decision_distribution.png
├── 01_data_exploration_and_prep.py
├── 02_fuzzy_controller.py
├── 03_visualize_demo.py
└── README.md
```

## License & Data Attribution

- **Source Code:** The Python implementation, fuzzy inference engine, and visualization scripts in this repository are licensed under the **MIT License**.
- **Dataset:** The flight telemetry dataset (`fin.csv`) is sourced from Kaggle ([Drone Flight Video with Telemetry (GPS & ESC)]([https://www.kaggle.com/datasets/kunalkarnik95/drone-flight-video-with-telemetry-gps-esc](https://www.kaggle.com/datasets/kunalkarnik95/drone-flight-video-with-telemetry-gps-esc/code))), where its license is listed as _Unknown_. It is referenced and utilized in this project strictly for non-commercial, academic, and educational purposes.
