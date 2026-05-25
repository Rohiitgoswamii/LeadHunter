"""
India Cities Database + Fuzzy Matching
Returns city suggestions using difflib (stdlib, no extra deps)
"""
from difflib import get_close_matches
from fastapi import APIRouter
from pydantic import BaseModel

router = APIRouter()

# Comprehensive India cities list (major + tier-2 + tier-3)
INDIA_CITIES = [
    # Madhya Pradesh
    "Indore", "Bhopal", "Jabalpur", "Gwalior", "Ujjain", "Sagar", "Rewa",
    "Satna", "Dewas", "Chhindwara", "Ratlam", "Singrauli", "Burhanpur",
    "Khandwa", "Morena", "Bhind", "Shivpuri", "Vidisha", "Damoh", "Mandsaur",

    # Maharashtra
    "Mumbai", "Pune", "Nagpur", "Nashik", "Aurangabad", "Solapur", "Kolhapur",
    "Amravati", "Nanded", "Sangli", "Malegaon", "Jalgaon", "Akola", "Latur",
    "Dhule", "Ahmednagar", "Chandrapur", "Parbhani", "Ichalkaranji", "Thane",
    "Navi Mumbai", "Vasai", "Bhiwandi",

    # Delhi / NCR
    "Delhi", "New Delhi", "Noida", "Gurgaon", "Gurugram", "Faridabad",
    "Ghaziabad", "Greater Noida",

    # Uttar Pradesh
    "Lucknow", "Kanpur", "Agra", "Varanasi", "Allahabad", "Prayagraj",
    "Meerut", "Bareilly", "Aligarh", "Moradabad", "Gorakhpur", "Mathura",
    "Firozabad", "Saharanpur", "Muzaffarnagar", "Jhansi", "Rampur",
    "Shahjahanpur", "Hapur", "Etawah",

    # Rajasthan
    "Jaipur", "Jodhpur", "Udaipur", "Kota", "Bikaner", "Ajmer", "Bhilwara",
    "Alwar", "Sikar", "Sri Ganganagar", "Pali", "Nagaur", "Chittorgarh",
    "Tonk", "Bharatpur",

    # Gujarat
    "Ahmedabad", "Surat", "Vadodara", "Rajkot", "Bhavnagar", "Jamnagar",
    "Gandhinagar", "Junagadh", "Anand", "Nadiad", "Morbi", "Surendranagar",
    "Mehsana", "Bharuch",

    # Karnataka
    "Bangalore", "Bengaluru", "Mysore", "Mysuru", "Hubli", "Dharwad",
    "Mangalore", "Belgaum", "Bellary", "Davangere", "Shimoga", "Tumkur",
    "Bijapur", "Gulbarga",

    # Tamil Nadu
    "Chennai", "Coimbatore", "Madurai", "Tiruchirappalli", "Trichy", "Salem",
    "Tirunelveli", "Tiruppur", "Vellore", "Erode", "Thoothukudi", "Dindigul",
    "Thanjavur", "Ranipet",

    # Andhra Pradesh / Telangana
    "Hyderabad", "Secunderabad", "Warangal", "Visakhapatnam", "Vijayawada",
    "Guntur", "Tirupati", "Kurnool", "Nellore", "Karimnagar", "Khammam",
    "Nizamabad", "Rajahmundry",

    # West Bengal
    "Kolkata", "Howrah", "Durgapur", "Asansol", "Siliguri", "Bardhaman",
    "Malda", "Baharampur", "Habra", "Kharagpur",

    # Bihar
    "Patna", "Gaya", "Bhagalpur", "Muzaffarpur", "Darbhanga", "Purnia",
    "Arrah", "Begusarai", "Katihar", "Munger",

    # Punjab / Haryana
    "Chandigarh", "Ludhiana", "Amritsar", "Jalandhar", "Patiala",
    "Bathinda", "Mohali", "Ambala", "Rohtak", "Hisar", "Panipat", "Karnal",

    # Kerala
    "Thiruvananthapuram", "Kochi", "Kozhikode", "Thrissur", "Kollam",
    "Kannur", "Alappuzha", "Palakkad", "Malappuram",

    # Himachal / Uttarakhand
    "Shimla", "Manali", "Dharamsala", "Dehradun", "Haridwar", "Rishikesh",
    "Nainital", "Roorkee",

    # Odisha
    "Bhubaneswar", "Cuttack", "Rourkela", "Berhampur", "Sambalpur",

    # Jharkhand / Chhattisgarh
    "Ranchi", "Jamshedpur", "Dhanbad", "Bokaro", "Raipur", "Bhilai",
    "Durg", "Bilaspur", "Korba",

    # Assam / NE
    "Guwahati", "Silchar", "Dibrugarh", "Jorhat",

    # J&K / Goa
    "Srinagar", "Jammu", "Panaji", "Margao", "Vasco",
]

INDIA_CITIES_LOWER = {c.lower(): c for c in INDIA_CITIES}


class CityRequest(BaseModel):
    query: str


@router.post("/validate-city")
def validate_city(req: CityRequest):
    query = req.query.strip()
    q_lower = query.lower()

    # Exact match
    if q_lower in INDIA_CITIES_LOWER:
        return {"valid": True, "matched": INDIA_CITIES_LOWER[q_lower], "suggestions": []}

    # Starts with match
    starts = [c for c in INDIA_CITIES if c.lower().startswith(q_lower)]
    if starts:
        return {"valid": True, "matched": starts[0], "suggestions": starts[:5]}

    # Fuzzy match
    all_lower = list(INDIA_CITIES_LOWER.keys())
    close = get_close_matches(q_lower, all_lower, n=5, cutoff=0.5)
    suggestions = [INDIA_CITIES_LOWER[c] for c in close]

    if suggestions:
        return {"valid": False, "matched": None, "suggestions": suggestions}

    return {"valid": False, "matched": None, "suggestions": []}


@router.get("/cities")
def get_cities():
    return {"cities": sorted(INDIA_CITIES)}
