"""Curated skill taxonomy used for JD parsing and candidate matching.

Grouped by domain so the JD parser and synthetic data generator can pull
consistent, realistic skill sets rather than free-form guesses.
"""

SKILL_DOMAINS: dict[str, list[str]] = {
    "software_engineering": [
        "Python", "Java", "JavaScript", "TypeScript", "Go", "C++", "C#", "Rust",
        "Node.js", "React", "Angular", "Vue.js", "Django", "Flask", "FastAPI",
        "Spring Boot", "REST APIs", "GraphQL", "Microservices", "Docker",
        "Kubernetes", "AWS", "Azure", "GCP", "CI/CD", "Git", "PostgreSQL",
        "MySQL", "MongoDB", "Redis", "Kafka", "RabbitMQ", "System Design",
        "Unit Testing", "Terraform", "Linux",
    ],
    "data_science": [
        "Python", "R", "SQL", "Machine Learning", "Deep Learning", "TensorFlow",
        "PyTorch", "scikit-learn", "Pandas", "NumPy", "NLP", "Computer Vision",
        "Data Visualization", "Tableau", "Power BI", "Statistics", "A/B Testing",
        "Feature Engineering", "MLOps", "Spark", "Hadoop", "Airflow",
        "Data Warehousing", "ETL", "Big Query", "LLMs", "Generative AI",
    ],
    "product_management": [
        "Product Strategy", "Roadmapping", "User Research", "A/B Testing",
        "Agile", "Scrum", "JIRA", "Stakeholder Management", "SQL",
        "Product Analytics", "Go-To-Market", "Wireframing", "Figma",
        "Competitive Analysis", "OKRs", "Prioritization", "Customer Discovery",
    ],
    "design": [
        "Figma", "Sketch", "Adobe XD", "Photoshop", "Illustrator",
        "User Research", "Wireframing", "Prototyping", "Design Systems",
        "Interaction Design", "Usability Testing", "Typography", "UI Design",
        "UX Writing", "Motion Design",
    ],
    "sales_marketing": [
        "CRM", "Salesforce", "Lead Generation", "Negotiation", "B2B Sales",
        "Account Management", "SEO", "SEM", "Google Ads", "Content Marketing",
        "Email Marketing", "Marketing Automation", "HubSpot", "Growth Hacking",
        "Brand Strategy", "Market Research", "Social Media Marketing",
    ],
    "devops_infra": [
        "AWS", "Azure", "GCP", "Docker", "Kubernetes", "Terraform", "Ansible",
        "Jenkins", "CI/CD", "Prometheus", "Grafana", "Linux", "Networking",
        "Site Reliability", "Bash Scripting", "Helm", "Cloud Security",
    ],
    "finance_ops": [
        "Financial Modeling", "Excel", "SAP", "Budgeting", "Forecasting",
        "Accounts Reconciliation", "GST", "Taxation", "Audit", "Power BI",
        "Cost Analysis", "Process Improvement", "ERP", "Compliance",
    ],
    "hr": [
        "Talent Acquisition", "HRIS", "Onboarding", "Employee Relations",
        "Performance Management", "Compensation & Benefits", "HR Analytics",
        "Workday", "SuccessFactors", "Statutory Compliance",
    ],
}

ALL_SKILLS: list[str] = sorted({s for skills in SKILL_DOMAINS.values() for s in skills})

DOMAIN_TITLES: dict[str, list[str]] = {
    "software_engineering": [
        "Software Engineer", "Senior Software Engineer", "Backend Engineer",
        "Frontend Engineer", "Full Stack Developer", "Staff Engineer",
        "Engineering Manager", "Principal Engineer",
    ],
    "data_science": [
        "Data Scientist", "Senior Data Scientist", "Machine Learning Engineer",
        "Data Analyst", "AI Engineer", "Data Engineer", "Applied Scientist",
    ],
    "product_management": [
        "Product Manager", "Senior Product Manager", "Associate Product Manager",
        "Group Product Manager", "Product Owner",
    ],
    "design": [
        "UI/UX Designer", "Senior Product Designer", "Visual Designer",
        "Design Lead", "UX Researcher",
    ],
    "sales_marketing": [
        "Sales Executive", "Business Development Manager", "Marketing Manager",
        "Digital Marketing Specialist", "Account Executive", "Growth Manager",
    ],
    "devops_infra": [
        "DevOps Engineer", "Site Reliability Engineer", "Cloud Engineer",
        "Infrastructure Engineer", "Platform Engineer",
    ],
    "finance_ops": [
        "Financial Analyst", "Finance Manager", "Accounts Manager",
        "Operations Manager", "Business Analyst",
    ],
    "hr": [
        "HR Executive", "Talent Acquisition Specialist", "HR Business Partner",
        "HR Manager",
    ],
}

EDUCATION_LEVELS = ["Diploma", "Bachelor's", "Master's", "PhD"]
EDUCATION_RANK = {level: i for i, level in enumerate(EDUCATION_LEVELS)}

EDUCATION_FIELDS = [
    "Computer Science", "Information Technology", "Electronics Engineering",
    "Mechanical Engineering", "Business Administration", "Statistics",
    "Mathematics", "Economics", "Design", "Commerce", "Data Science",
]

INDIAN_CITIES = [
    "Bengaluru", "Hyderabad", "Pune", "Chennai", "Mumbai", "Gurugram",
    "Noida", "Delhi", "Kolkata", "Ahmedabad", "Kochi", "Jaipur", "Indore",
    "Chandigarh", "Coimbatore",
]
