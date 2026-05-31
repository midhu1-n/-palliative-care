# System Data Flow Diagram (Level 1)

This diagram represents the **Definitive System Architecture** based on the specific roles of Head Nurse (Controller), Patient (Requester), and Doctor (Analyst).

### **Core Logic Definition**
*   **Head Nurse (Central Role)**: Direct control over all processes. Can register, schedule, allocate directly AND approve incoming requests.
*   **Patient (Requester)**: Cannot write to DB directly. Sends **Requests** (Registration, Visit, Material) which must be processed/approved by the Nurse.
*   **Doctor (Supervisor)**: Read-only access for Analytics/History, but can input **Care Plans** to guide the Nurse.

![Data Flow Diagram](data_flow_diagram_master.png)

```mermaid
graph TD
    %% --- Entities ---
    N[Head Nurse]
    Pt[Patient]
    Dr[Doctor]
    AI[AI Services]

    %% --- Processes ---
    P1((1.0 Manage<br>Patients))
    P2((2.0 Manage<br>Visits))
    P3((3.0 Manage<br>Inventory))
    P4((4.0 Analytics<br>& Reports))

    %% --- Data Stores ---
    D1[(D1 Patient DB)]
    D2[(D2 Visit Logs)]
    D3[(D3 Inventory)]

    %% ==========================================
    %% 1.0 PATIENT REGISTRATION (Hybrid Flow)
    %% ==========================================
    %% Direct Path
    N -- "Direct Registration" --> P1
    P1 -- "Save Profile" --> D1
    
    %% Request Path
    Pt -- "Registration Request" --> P1
    P1 -- "Request Alert" --> N
    N -- "Approve Request" --> P1
    
    %% Output
    P1 -- "Registration Status" --> Pt

    %% ==========================================
    %% 2.0 VISIT MANAGEMENT (Core Function)
    %% ==========================================
    %% Scheduling (Direct & Request)
    N -- "Schedule Visit" --> P2
    Pt -- "Request Visit" --> P2
    P2 -- "Request Alert" --> N
    P2 -- "Save Appointment" --> D2
    
    %% Execution (Nurse Only)
    N -- "Voice Input / Vitals" --> P2
    P2 -- "Raw Audio" --> AI
    AI -- "Translation / AI Score" --> P2
    P2 -- "Update Visit Log" --> D2
    
    %% Care Planning (Doctor)
    Dr -- "Review History" --> P2
    D2 -. "Fetch History" .-> P2
    Dr -- "Suggest Care Plan" --> P2
    P2 -- "Display Care Plan" --> N
    
    %% History View
    P2 -- "View Visit History" --> Pt

    %% ==========================================
    %% 3.0 INVENTORY MANAGEMENT
    %% ==========================================
    %% Management
    N -- "Add / Restock Items" --> P3
    P3 -- "Update Stock" --> D3
    
    %% Allocation (Direct & Request)
    Pt -- "Request Material" --> P3
    P3 -- "Request Alert" --> N
    N -- "Allocate / Approve" --> P3
    P3 -- "Log Allocation" --> D3
    
    %% View
    P3 -- "View Allocations" --> Pt

    %% ==========================================
    %% 4.0 ANALYTICS & REPORTS
    %% ==========================================
    %% Inputs
    D1 --> P4
    D2 --> P4
    D3 --> P4
    
    %% Outputs
    N -- "Request Reports" --> P4
    Dr -- "Request Reports" --> P4
    P4 -- "Patient Analytics / Exports" --> N
    P4 -- "Global Analytics / Exports" --> Dr
```
