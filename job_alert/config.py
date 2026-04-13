KEYWORDS = [
    "Developer",
    "software engineer",
    "backend engineer",
    "full stack engineer",
    "cloud engineer",
    "SRE",
    "site reliability engineer",
    "devops engineer",
    "platform engineer",
    "QA engineer",
    "quality assurance engineer",
    "test engineer",
    "software tester",
    "automation engineer",
    "SDET",
    "data engineer",
    "data analyst",
    "data scientist",
    "analytics engineer",
    "business intelligence engineer",
    "BI developer",
    "product owner",
    "technical product owner",
    "product manager",
    "IT administrator",
    "IT specialist",
    "IT consultant",
    "IT manager",
    "IT support",
    "systems administrator",
    "sysadmin",
    "network engineer",
    "infrastructure engineer",
    "robotics engineer",
    "embedded systems engineer",
    "firmware engineer",
    "computer vision engineer",
    "ROS developer",
    "perception engineer",
]

CATEGORIES: dict[str, list[str]] = {
    "Backend / Software": [
        "Developer", "software engineer", "backend engineer",
    ],
    "Full Stack": [
        "full stack engineer",
    ],
    "Cloud / DevOps / SRE": [
        "cloud engineer", "SRE", "site reliability engineer",
        "devops engineer", "platform engineer",
    ],
    "Testing / QA": [
        "QA engineer", "quality assurance engineer", "test engineer",
        "software tester", "automation engineer", "SDET",
    ],
    "Data": [
        "data engineer", "data analyst", "data scientist",
        "analytics engineer", "business intelligence engineer", "BI developer",
    ],
    "Product": [
        "product owner", "technical product owner",
        "product manager", "IT product owner",
    ],
    "IT & Operations": [
        "IT administrator", "IT specialist", "IT consultant",
        "IT manager", "IT support", "systems administrator",
        "sysadmin", "network engineer", "infrastructure engineer",
    ],
    "Robotics / Embedded": [
        "robotics engineer", "embedded systems engineer", "firmware engineer",
        "computer vision engineer", "ROS developer", "perception engineer",
    ],
    "Internships": [
        "internship", "Praktikum",
    ],
}

LOCATION       = "Germany"
INDEED_COUNTRY = "germany"

INTERVAL         = 900
PAGE_FETCH_DELAY = 5
HOURS_OLD        = 24

APPLICANT_CUTOFF = 3000

WORK_TYPES = [
    # "remote",
    "on-site",
    "hybrid",
]

EMPLOYMENT_TYPES = [
    "fulltime",
    "parttime",
    # "contract",
    "internship",
    # "temporary",
]

# JobSpy values: internship, entry_level, associate, mid_senior_level, director, executive
EXPERIENCE_LEVELS = [
    "internship",
    "entry_level",
    "associate",
    "mid_senior_level",
    # "director",
    # "executive",
]

import os as _os
_HERE = _os.path.dirname(_os.path.abspath(__file__))
_ROOT = _os.path.dirname(_HERE)

LOG_FILE = _os.path.join(_ROOT, "logs", "job_alert.log")
APP_NAME = "Job Alert"

# Set LI_AT_COOKIE in your terminal — do not paste it here
# Windows CMD:        set LI_AT_COOKIE=your_value_here
# Windows PowerShell: $env:LI_AT_COOKIE="your_value_here"

PROXIES = [
    # "http://user:pass@proxy1:port",
]
