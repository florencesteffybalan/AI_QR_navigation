import base64
from io import BytesIO
from flask import Flask, render_template, request, jsonify
import qrcode
from thefuzz import process, fuzz

app = Flask(__name__)

# Predefined list of Tamil Nadu districts and major cities
TN_LOCATIONS = [
    "Ariyalur", "Chengalpattu", "Chennai", "Coimbatore", "Cuddalore", "Dharmapuri",
    "Dindigul", "Erode", "Kallakurichi", "Kanchipuram", "Kanyakumari", "Karur",
    "Krishnagiri", "Madurai", "Mayiladuthurai", "Nagapattinam", "Namakkal",
    "Nilgiris", "Perambalur", "Pudukkottai", "Ramanathapuram", "Ranipet", "Salem",
    "Sivaganga", "Tenkasi", "Thanjavur", "Theni", "Thoothukudi", "Tiruchirappalli",
    "Tirunelveli", "Tirupathur", "Tiruppur", "Tiruvallur", "Tiruvannamalai",
    "Tiruvarur", "Vellore", "Viluppuram", "Virudhunagar"
]

# Tamil names mapping
TN_TAMIL_NAMES = {
    "Ariyalur": "அரியலூர்", "Chengalpattu": "செங்கல்பட்டு", "Chennai": "சென்னை",
    "Coimbatore": "கோயம்புத்தூர்", "Cuddalore": "கடலூர்", "Dharmapuri": "தர்மபுரி",
    "Dindigul": "திண்டுக்கல்", "Erode": "ஈரோடு", "Kallakurichi": "கள்ளக்குறிச்சி",
    "Kanchipuram": "காஞ்சிபுரம்", "Kanyakumari": "கன்னியாகுமரி", "Karur": "கரூர்",
    "Krishnagiri": "கிருஷ்ணகிரி", "Madurai": "மதுரை", "Mayiladuthurai": "மயிலாடுதுறை",
    "Nagapattinam": "நாகப்பட்டினம்", "Namakkal": "நாமக்கல்", "Nilgiris": "நீலகிரி",
    "Perambalur": "பெரம்பலூர்", "Pudukkottai": "புதுக்கோட்டை",
    "Ramanathapuram": "ராமநாதபுரம்", "Ranipet": "ராணிப்பேட்டை", "Salem": "சேலம்",
    "Sivaganga": "சிவகங்கை", "Tenkasi": "தென்காசி", "Thanjavur": "தஞ்சாவூர்",
    "Theni": "தேனி", "Thoothukudi": "தூத்துக்குடி",
    "Tiruchirappalli": "திருச்சிராப்பள்ளி", "Tirunelveli": "திருநெல்வேலி",
    "Tirupathur": "திருப்பத்தூர்", "Tiruppur": "திருப்பூர்",
    "Tiruvallur": "திருவள்ளூர்", "Tiruvannamalai": "திருவண்ணாமலை",
    "Tiruvarur": "திருவாரூர்", "Vellore": "வேலூர்", "Viluppuram": "விழுப்புரம்",
    "Virudhunagar": "விருதுநகர்"
}

# Nearby places data for each district
NEARBY_PLACES = {
    "Chennai": [
        {"name": "Marina Beach", "name_ta": "மெரீனா கடற்கரை", "type": "Beach", "type_ta": "கடற்கரை"},
        {"name": "Kapaleeshwarar Temple", "name_ta": "கபாலீஸ்வரர் கோவில்", "type": "Temple", "type_ta": "கோவில்"},
        {"name": "Fort St. George", "name_ta": "புனித ஜார்ஜ் கோட்டை", "type": "Monument", "type_ta": "நினைவிடம்"},
        {"name": "Government Museum", "name_ta": "அரசு அருங்காட்சியகம்", "type": "Museum", "type_ta": "அருங்காட்சியகம்"},
        {"name": "Valluvar Kottam", "name_ta": "வள்ளுவர் கோட்டம்", "type": "Monument", "type_ta": "நினைவிடம்"},
    ],
    "Madurai": [
        {"name": "Meenakshi Amman Temple", "name_ta": "மீனாட்சி அம்மன் கோவில்", "type": "Temple", "type_ta": "கோவில்"},
        {"name": "Thirumalai Nayakkar Palace", "name_ta": "திருமலை நாயக்கர் மகால்", "type": "Palace", "type_ta": "அரண்மனை"},
        {"name": "Gandhi Memorial Museum", "name_ta": "காந்தி நினைவு அருங்காட்சியகம்", "type": "Museum", "type_ta": "அருங்காட்சியகம்"},
        {"name": "Alagar Kovil", "name_ta": "அழகர் கோவில்", "type": "Temple", "type_ta": "கோவில்"},
        {"name": "Vaigai Dam", "name_ta": "வைகை அணை", "type": "Dam", "type_ta": "அணை"},
    ],
    "Coimbatore": [
        {"name": "Marudamalai Temple", "name_ta": "மருதமலை கோவில்", "type": "Temple", "type_ta": "கோவில்"},
        {"name": "Dhyanalinga", "name_ta": "தியானலிங்கம்", "type": "Spiritual", "type_ta": "ஆன்மீகம்"},
        {"name": "VOC Park & Zoo", "name_ta": "VOC பூங்கா & உயிரியல் பூங்கா", "type": "Park", "type_ta": "பூங்கா"},
        {"name": "Siruvani Waterfalls", "name_ta": "சிறுவாணி அருவி", "type": "Waterfall", "type_ta": "அருவி"},
        {"name": "Kovai Kutralam", "name_ta": "கோவை குற்றாலம்", "type": "Waterfall", "type_ta": "அருவி"},
    ],
    "Thanjavur": [
        {"name": "Brihadeeswarar Temple", "name_ta": "பிரகதீஸ்வரர் கோவில்", "type": "Temple", "type_ta": "கோவில்"},
        {"name": "Thanjavur Royal Palace", "name_ta": "தஞ்சாவூர் அரண்மனை", "type": "Palace", "type_ta": "அரண்மனை"},
        {"name": "Saraswathi Mahal Library", "name_ta": "சரஸ்வதி மகால் நூலகம்", "type": "Library", "type_ta": "நூலகம்"},
        {"name": "Schwartz Church", "name_ta": "ஸ்வார்ட்ஸ் தேவாலயம்", "type": "Church", "type_ta": "தேவாலயம்"},
        {"name": "Gangaikonda Cholapuram", "name_ta": "கங்கைகொண்ட சோழபுரம்", "type": "Temple", "type_ta": "கோவில்"},
    ],
    "Tiruchirappalli": [
        {"name": "Rockfort Temple", "name_ta": "மலைக்கோட்டை கோவில்", "type": "Temple", "type_ta": "கோவில்"},
        {"name": "Sri Ranganathaswamy Temple", "name_ta": "ஸ்ரீரங்கநாதசுவாமி கோவில்", "type": "Temple", "type_ta": "கோவில்"},
        {"name": "Jambukeswarar Temple", "name_ta": "ஜம்புகேஸ்வரர் கோவில்", "type": "Temple", "type_ta": "கோவில்"},
        {"name": "Kallanai Dam", "name_ta": "கல்லணை", "type": "Dam", "type_ta": "அணை"},
        {"name": "Mukkombu", "name_ta": "முக்கொம்பு", "type": "Park", "type_ta": "பூங்கா"},
    ],
    "Kanyakumari": [
        {"name": "Vivekananda Rock Memorial", "name_ta": "விவேகானந்தர் பாறை நினைவிடம்", "type": "Monument", "type_ta": "நினைவிடம்"},
        {"name": "Thiruvalluvar Statue", "name_ta": "திருவள்ளுவர் சிலை", "type": "Statue", "type_ta": "சிலை"},
        {"name": "Padmanabhapuram Palace", "name_ta": "பத்மநாபபுரம் அரண்மனை", "type": "Palace", "type_ta": "அரண்மனை"},
        {"name": "Kanyakumari Beach", "name_ta": "கன்னியாகுமரி கடற்கரை", "type": "Beach", "type_ta": "கடற்கரை"},
        {"name": "Mathur Hanging Bridge", "name_ta": "மதூர் தொங்கு பாலம்", "type": "Bridge", "type_ta": "பாலம்"},
    ],
    "Tirunelveli": [
        {"name": "Nellaiappar Temple", "name_ta": "நெல்லையப்பர் கோவில்", "type": "Temple", "type_ta": "கோவில்"},
        {"name": "Courtallam Falls", "name_ta": "குற்றாலம் அருவி", "type": "Waterfall", "type_ta": "அருவி"},
        {"name": "Krishnapuram Palace", "name_ta": "கிருஷ்ணாபுரம் அரண்மனை", "type": "Palace", "type_ta": "அரண்மனை"},
        {"name": "Mundanthurai Tiger Reserve", "name_ta": "முண்டந்துறை புலிக்காப்பகம்", "type": "Wildlife", "type_ta": "வனவிலங்கு"},
        {"name": "Papanasam", "name_ta": "பாபநாசம்", "type": "Waterfall", "type_ta": "அருவி"},
    ],
    "Thoothukudi": [
        {"name": "Our Lady of Snows Basilica", "name_ta": "பனிமய மாதா பேராலயம்", "type": "Church", "type_ta": "தேவாலயம்"},
        {"name": "Hare Island", "name_ta": "முயல் தீவு", "type": "Island", "type_ta": "தீவு"},
        {"name": "Kalugumalai Jain Beds", "name_ta": "கழுகுமலை சமணப் படுக்கைகள்", "type": "Monument", "type_ta": "நினைவிடம்"},
        {"name": "Tiruchendur Murugan Temple", "name_ta": "திருச்செந்தூர் முருகன் கோவில்", "type": "Temple", "type_ta": "கோவில்"},
        {"name": "Manapad Beach", "name_ta": "மணப்பாடு கடற்கரை", "type": "Beach", "type_ta": "கடற்கரை"},
    ],
    "Vellore": [
        {"name": "Vellore Fort", "name_ta": "வேலூர் கோட்டை", "type": "Fort", "type_ta": "கோட்டை"},
        {"name": "Golden Temple", "name_ta": "தங்க கோவில்", "type": "Temple", "type_ta": "கோவில்"},
        {"name": "Jalakandeswarar Temple", "name_ta": "ஜலகண்டேஸ்வரர் கோவில்", "type": "Temple", "type_ta": "கோவில்"},
        {"name": "Amirthi Zoological Park", "name_ta": "அமிர்தி உயிரியல் பூங்கா", "type": "Park", "type_ta": "பூங்கா"},
        {"name": "Yelagiri Hills", "name_ta": "ஏலகிரி மலை", "type": "Hill Station", "type_ta": "மலைவாசஸ்தலம்"},
    ],
    "Salem": [
        {"name": "Yercaud", "name_ta": "ஏற்காடு", "type": "Hill Station", "type_ta": "மலைவாசஸ்தலம்"},
        {"name": "Mettur Dam", "name_ta": "மேட்டூர் அணை", "type": "Dam", "type_ta": "அணை"},
        {"name": "Sugavaneswarar Temple", "name_ta": "சுகவனேஸ்வரர் கோவில்", "type": "Temple", "type_ta": "கோவில்"},
        {"name": "Kiliyur Falls", "name_ta": "கிளியூர் அருவி", "type": "Waterfall", "type_ta": "அருவி"},
        {"name": "Salem Steel Plant", "name_ta": "சேலம் எஃகு ஆலை", "type": "Industrial", "type_ta": "தொழிற்சாலை"},
    ],
    "Nilgiris": [
        {"name": "Ooty Botanical Garden", "name_ta": "ஊட்டி தாவரவியல் பூங்கா", "type": "Garden", "type_ta": "பூங்கா"},
        {"name": "Ooty Lake", "name_ta": "ஊட்டி ஏரி", "type": "Lake", "type_ta": "ஏரி"},
        {"name": "Nilgiri Mountain Railway", "name_ta": "நீலகிரி மலை ரயில்", "type": "Railway", "type_ta": "ரயில்"},
        {"name": "Doddabetta Peak", "name_ta": "தொட்டபெட்டா சிகரம்", "type": "Peak", "type_ta": "சிகரம்"},
        {"name": "Coonoor", "name_ta": "குன்னூர்", "type": "Hill Station", "type_ta": "மலைவாசஸ்தலம்"},
    ],
    "Kanchipuram": [
        {"name": "Ekambareswarar Temple", "name_ta": "ஏகாம்பரநாதர் கோவில்", "type": "Temple", "type_ta": "கோவில்"},
        {"name": "Kamakshi Amman Temple", "name_ta": "காமாட்சி அம்மன் கோவில்", "type": "Temple", "type_ta": "கோவில்"},
        {"name": "Varadharaja Perumal Temple", "name_ta": "வரதராஜ பெருமாள் கோவில்", "type": "Temple", "type_ta": "கோவில்"},
        {"name": "Kailasanathar Temple", "name_ta": "கைலாசநாதர் கோவில்", "type": "Temple", "type_ta": "கோவில்"},
        {"name": "Vedanthangal Bird Sanctuary", "name_ta": "வேடந்தாங்கல் பறவைகள் சரணாலயம்", "type": "Sanctuary", "type_ta": "சரணாலயம்"},
    ],
    "Erode": [
        {"name": "Bhavani Sangameshwarar Temple", "name_ta": "பவானி சங்கமேஸ்வரர் கோவில்", "type": "Temple", "type_ta": "கோவில்"},
        {"name": "Bannari Amman Temple", "name_ta": "பன்னாரி அம்மன் கோவில்", "type": "Temple", "type_ta": "கோவில்"},
        {"name": "Kodiveri Dam", "name_ta": "கொடிவேரி அணை", "type": "Dam", "type_ta": "அணை"},
        {"name": "Sathyamangalam Wildlife Sanctuary", "name_ta": "சத்தியமங்கலம் வனவிலங்கு சரணாலயம்", "type": "Wildlife", "type_ta": "வனவிலங்கு"},
        {"name": "Bhavanisagar Dam", "name_ta": "பவானிசாகர் அணை", "type": "Dam", "type_ta": "அணை"},
    ],
    "Ramanathapuram": [
        {"name": "Ramanathaswamy Temple", "name_ta": "ராமநாதசுவாமி கோவில்", "type": "Temple", "type_ta": "கோவில்"},
        {"name": "Dhanushkodi", "name_ta": "தனுஷ்கோடி", "type": "Beach", "type_ta": "கடற்கரை"},
        {"name": "Pamban Bridge", "name_ta": "பாம்பன் பாலம்", "type": "Bridge", "type_ta": "பாலம்"},
        {"name": "Abdul Rahman Mosque", "name_ta": "அப்துல் ரகுமான் மசூதி", "type": "Mosque", "type_ta": "மசூதி"},
        {"name": "Adam's Bridge", "name_ta": "ஆதாம் பாலம்", "type": "Natural", "type_ta": "இயற்கை"},
    ],
}

# Chatbot knowledge base
CHATBOT_KNOWLEDGE = {
    "greetings": {
        "en": "Hello! 👋 I'm your Tamil Nadu Navigation Assistant. I can help you with:\n• Finding places to visit\n• Getting directions\n• Generating QR codes for locations\n• Information about Tamil Nadu districts\n\nJust ask me anything!",
        "ta": "வணக்கம்! 👋 நான் உங்கள் தமிழ்நாடு வழிகாட்டி உதவியாளர். நான் உங்களுக்கு உதவ முடியும்:\n• சுற்றுலா இடங்களைக் கண்டறிய\n• வழிகாட்டுதல் பெற\n• இடங்களுக்கு QR குறியீடுகளை உருவாக்க\n• தமிழ்நாடு மாவட்டங்கள் பற்றிய தகவல்கள்\n\nஎதையும் கேளுங்கள்!"
    },
    "help": {
        "en": "Here's what I can do:\n\n📍 **Find places**: Ask 'What to see in Chennai?' or 'Nearby places in Madurai'\n🗺️ **Directions**: Ask 'How to reach Ooty from Chennai?'\n📱 **QR Code**: Ask 'Generate QR for Thanjavur'\n📋 **Info**: Ask 'Tell me about Kanyakumari'\n🔄 **Language**: Ask 'Switch to Tamil' or type in Tamil",
        "ta": "நான் என்ன செய்ய முடியும்:\n\n📍 **இடங்களைக் கண்டறிய**: 'சென்னையில் என்ன பார்க்கலாம்?' என்று கேளுங்கள்\n🗺️ **வழிகாட்டுதல்**: 'சென்னையிலிருந்து ஊட்டி எப்படி போவது?' என்று கேளுங்கள்\n📱 **QR குறியீடு**: 'தஞ்சாவூருக்கு QR உருவாக்கு' என்று கேளுங்கள்\n📋 **தகவல்**: 'கன்னியாகுமரி பற்றி சொல்லுங்கள்' என்று கேளுங்கள்"
    },
    "district_info": {
        "Chennai": {
            "en": "🏙️ **Chennai** (formerly Madras) is the capital city of Tamil Nadu. It's known for Marina Beach (2nd longest urban beach in the world), rich cultural heritage, IT industry, and delicious South Indian cuisine. Key areas: T. Nagar, Mylapore, Anna Nagar, Adyar.",
            "ta": "🏙️ **சென்னை** (முன்னர் மெட்ராஸ்) தமிழ்நாட்டின் தலைநகரம். மெரீனா கடற்கரை (உலகின் 2வது நீளமான நகர கடற்கரை), வளமான கலாச்சார பாரம்பரியம், தகவல் தொழில்நுட்பத் துறை மற்றும் சுவையான தென்னிந்திய உணவுக்கு புகழ் பெற்றது."
        },
        "Madurai": {
            "en": "🏛️ **Madurai** is one of the oldest continuously inhabited cities in the world. Famous for the magnificent Meenakshi Amman Temple, it's known as the 'City of Temples' and the 'Athens of the East'. Don't miss the Jigarthanda drink!",
            "ta": "🏛️ **மதுரை** உலகின் மிகப் பழமையான தொடர்ச்சியான நகரங்களில் ஒன்று. மீனாட்சி அம்மன் கோவிலுக்கு புகழ் பெற்ற இது 'கோவில்கள் நகரம்' மற்றும் 'கிழக்கின் ஏதென்ஸ்' என்று அழைக்கப்படுகிறது."
        },
        "Coimbatore": {
            "en": "🏭 **Coimbatore** is the 'Manchester of South India', a major industrial hub. Nestled at the foothills of the Western Ghats, it's known for textile manufacturing, engineering goods, and proximity to hill stations like Ooty and Valparai.",
            "ta": "🏭 **கோயம்புத்தூர்** 'தென்னிந்தியாவின் மான்செஸ்டர்', முக்கிய தொழிற்சாலை மையம். மேற்கு தொடர்ச்சி மலையின் அடிவாரத்தில் அமைந்துள்ளது."
        },
        "Thanjavur": {
            "en": "🎨 **Thanjavur** (Tanjore) is the 'Rice Bowl of Tamil Nadu'. Home to the UNESCO World Heritage Brihadeeswarar Temple, it's famous for Tanjore paintings, bronze sculptures, and Carnatic music traditions.",
            "ta": "🎨 **தஞ்சாவூர்** 'தமிழ்நாட்டின் நெல் கிண்ணம்'. UNESCO உலக பாரம்பரிய பிரகதீஸ்வரர் கோவிலின் இருப்பிடம், தஞ்சாவூர் ஓவியங்கள் மற்றும் கர்நாடக இசை பாரம்பரியத்துக்கு புகழ் பெற்றது."
        },
        "Kanyakumari": {
            "en": "🌅 **Kanyakumari** is the southernmost tip of mainland India where three oceans meet — Bay of Bengal, Arabian Sea, and Indian Ocean. Famous for stunning sunrise and sunset views, Vivekananda Rock Memorial, and the towering Thiruvalluvar Statue.",
            "ta": "🌅 **கன்னியாகுமரி** இந்தியாவின் தென்கோடி முனை, மூன்று கடல்கள் சங்கமிக்கும் இடம் — வங்காள விரிகுடா, அரபிக்கடல், இந்தியப் பெருங்கடல்."
        },
        "Tirunelveli": {
            "en": "🌊 **Tirunelveli** is known for the ancient Nellaiappar Temple, the famous Tirunelveli Halwa, and the nearby Courtallam waterfalls (the 'Spa of South India'). It's a major cultural center of southern Tamil Nadu.",
            "ta": "🌊 **திருநெல்வேலி** பழமையான நெல்லையப்பர் கோவில், புகழ்பெற்ற திருநெல்வேலி அல்வா மற்றும் குற்றாலம் அருவிகளுக்கு ('தென்னிந்தியாவின் ஸ்பா') புகழ் பெற்றது."
        },
        "Thoothukudi": {
            "en": "⚓ **Thoothukudi** (Tuticorin) is a major port city on the Coromandel Coast. Known for pearl diving heritage, salt pans, thermal power, and the beautiful Hare Island. The city has rich colonial-era architecture.",
            "ta": "⚓ **தூத்துக்குடி** கொரமாண்டல் கடற்கரையில் உள்ள முக்கிய துறைமுக நகரம். முத்து குளித்தல் பாரம்பரியம், உப்பளங்கள் மற்றும் அழகிய முயல் தீவுக்கு புகழ் பெற்றது."
        },
        "Nilgiris": {
            "en": "🏔️ **The Nilgiris** (Blue Mountains) is a picturesque hill district. Home to Ooty (the 'Queen of Hill Stations'), the UNESCO Heritage Nilgiri Mountain Railway (toy train), tea plantations, and the stunning Doddabetta Peak.",
            "ta": "🏔️ **நீலகிரி** (நீலமலை) ஒரு அழகிய மலை மாவட்டம். ஊட்டி ('மலைவாசஸ்தலங்களின் ராணி'), UNESCO பாரம்பரிய நீலகிரி மலை ரயில், தேயிலைத் தோட்டங்கள் ஆகியவை இங்கு உள்ளன."
        },
    },
    "transport": {
        "en": "🚌 **Getting around Tamil Nadu:**\n• **By Bus**: TNSTC & SETC operate extensive bus networks\n• **By Train**: Well-connected railway network\n• **By Air**: Airports in Chennai, Madurai, Coimbatore, Tiruchirappalli, Salem\n• **By Road**: NH44, NH48 are major highways",
        "ta": "🚌 **தமிழ்நாட்டில் பயணம்:**\n• **பேருந்து**: TNSTC & SETC விரிவான பேருந்து வலையமைப்புகள்\n• **ரயில்**: நன்கு இணைக்கப்பட்ட ரயில் வலையமைப்பு\n• **விமானம்**: சென்னை, மதுரை, கோயம்புத்தூர், திருச்சி, சேலம் விமான நிலையங்கள்"
    }
}

# UI Translations for multi-language
UI_TRANSLATIONS = {
    "en": {
        "app_title": "Smart QR Navigator",
        "hero_title_1": "Navigate Tamil Nadu",
        "hero_title_2": "Instantly",
        "hero_subtitle": "Enter any location in Tamil Nadu — we'll generate a QR code that opens Google Maps on any device.",
        "search_placeholder": "Search a Tamil Nadu location...",
        "generate_btn": "Generate QR Code",
        "generating": "Generating your QR code...",
        "scan_hint": "Scan with your phone camera to open Google Maps",
        "download_qr": "Download QR",
        "open_maps": "Open in Maps",
        "recent_searches": "📜 Recent Searches",
        "clear_all": "Clear All",
        "nearby_title": "🏛️ Nearby Places to Visit",
        "footer": "Built with ❤️ for Tamil Nadu Navigation • AI-Powered Smart QR System",
        "error_empty": "Please enter a location name.",
        "error_invalid": "Invalid location. Please select a valid Tamil Nadu location.",
        "chat_title": "🤖 AI Navigation Assistant",
        "chat_placeholder": "Ask me about Tamil Nadu...",
        "chat_welcome": "Hi! I'm your navigation assistant. Ask me about places, directions, or anything about Tamil Nadu! 😊"
    },
    "ta": {
        "app_title": "ஸ்மார்ட் QR வழிகாட்டி",
        "hero_title_1": "தமிழ்நாட்டை வழிகாட்டு",
        "hero_title_2": "உடனடியாக",
        "hero_subtitle": "தமிழ்நாட்டில் ஏதேனும் ஒரு இடத்தை உள்ளிடுங்கள் — Google Maps-ல் திறக்கும் QR குறியீட்டை நாங்கள் உருவாக்குவோம்.",
        "search_placeholder": "தமிழ்நாடு இடத்தை தேடுங்கள்...",
        "generate_btn": "QR குறியீடு உருவாக்கு",
        "generating": "உங்கள் QR குறியீட்டை உருவாக்குகிறது...",
        "scan_hint": "Google Maps-ல் திறக்க உங்கள் தொலைபேசி கேமராவால் ஸ்கேன் செய்யுங்கள்",
        "download_qr": "QR பதிவிறக்கம்",
        "open_maps": "Maps-ல் திற",
        "recent_searches": "📜 சமீபத்திய தேடல்கள்",
        "clear_all": "அனைத்தையும் நீக்கு",
        "nearby_title": "🏛️ அருகிலுள்ள சுற்றுலா இடங்கள்",
        "footer": "தமிழ்நாடு வழிகாட்டலுக்காக ❤️ உடன் உருவாக்கப்பட்டது • AI-Powered Smart QR System",
        "error_empty": "இடத்தின் பெயரை உள்ளிடவும்.",
        "error_invalid": "தவறான இடம். சரியான தமிழ்நாடு இடத்தைத் தேர்ந்தெடுக்கவும்.",
        "chat_title": "🤖 AI வழிகாட்டி உதவியாளர்",
        "chat_placeholder": "தமிழ்நாடு பற்றி கேளுங்கள்...",
        "chat_welcome": "வணக்கம்! நான் உங்கள் வழிகாட்டி உதவியாளர். இடங்கள், வழிகாட்டுதல்கள் அல்லது தமிழ்நாடு பற்றி எதையும் கேளுங்கள்! 😊"
    }
}


@app.route('/')
def index():
    return render_template('index.html')


@app.route('/get_translations', methods=['GET'])
def get_translations():
    lang = request.args.get('lang', 'en')
    if lang not in UI_TRANSLATIONS:
        lang = 'en'
    return jsonify(UI_TRANSLATIONS[lang])


@app.route('/suggest_location', methods=['GET'])
def suggest_location():
    query = request.args.get('query', '').strip()
    if not query:
        return jsonify([])

    # Use fuzzy matching to find top 5 suggestions, threshold 50 to allow spelling corrections
    results = process.extract(query, TN_LOCATIONS, limit=5)
    
    # Process returns a list of tuples: (matched_string, score)
    # We will return the matches that have a reasonable score
    suggestions = [match[0] for match in results if match[1] >= 40]
    
    return jsonify(suggestions)


@app.route('/nearby_places', methods=['GET'])
def nearby_places():
    location = request.args.get('location', '').strip()
    lang = request.args.get('lang', 'en')
    
    if not location:
        return jsonify([])
    
    # Fuzzy match to find the correct location name
    best_match = process.extractOne(location, TN_LOCATIONS)
    if not best_match or best_match[1] < 80:
        return jsonify([])
    
    matched_location = best_match[0]
    places = NEARBY_PLACES.get(matched_location, [])
    
    # Format based on language
    result = []
    for place in places:
        if lang == 'ta':
            result.append({
                "name": place.get("name_ta", place["name"]),
                "name_en": place["name"],
                "type": place.get("type_ta", place["type"])
            })
        else:
            result.append({
                "name": place["name"],
                "name_en": place["name"],
                "type": place["type"]
            })
    
    return jsonify(result)


@app.route('/generate_qr', methods=['POST'])
def generate_qr():
    data = request.get_json()
    location = data.get('location', '').strip()
    
    if not location:
        return jsonify({'error': 'Location is required'}), 400
        
    # Validate location (check if it matches one of our locations closely)
    best_match = process.extractOne(location, TN_LOCATIONS)
    if best_match and best_match[1] >= 80:
        validated_location = best_match[0]
    else:
        # If the user typed something completely different, return an error
        return jsonify({'error': 'Invalid location. Please select a valid Tamil Nadu location.'}), 400

    # Google Maps URL
    maps_url = f"https://www.google.com/maps/search/?api=1&query={validated_location.replace(' ', '+')},+Tamil+Nadu"
    
    # Generate QR code
    qr = qrcode.QRCode(
        version=1,
        error_correction=qrcode.constants.ERROR_CORRECT_H,
        box_size=10,
        border=4,
    )
    qr.add_data(maps_url)
    qr.make(fit=True)
    
    img = qr.make_image(fill_color="black", back_color="white")
    
    # Convert image to base64 to send to frontend
    buffered = BytesIO()
    img.save(buffered, format="PNG")
    img_str = base64.b64encode(buffered.getvalue()).decode("utf-8")
    
    # Get Tamil name
    tamil_name = TN_TAMIL_NAMES.get(validated_location, validated_location)
    
    return jsonify({
        'location': validated_location,
        'location_ta': tamil_name,
        'qr_code_base64': f"data:image/png;base64,{img_str}",
        'maps_url': maps_url
    })


@app.route('/chat', methods=['POST'])
def chat():
    data = request.get_json()
    message = data.get('message', '').strip().lower()
    lang = data.get('lang', 'en')
    
    if not message:
        return jsonify({'reply': ''})
    
    reply = process_chat_message(message, lang)
    return jsonify({'reply': reply})


def process_chat_message(message, lang='en'):
    """Process a chat message and return a response."""
    
    # Greetings
    greet_words = ['hello', 'hi', 'hey', 'vanakkam', 'வணக்கம்', 'start', 'நல்வரவு']
    if any(w in message for w in greet_words):
        return CHATBOT_KNOWLEDGE['greetings'][lang]
    
    # Help
    help_words = ['help', 'what can you do', 'உதவி', 'என்ன செய்ய']
    if any(w in message for w in help_words):
        return CHATBOT_KNOWLEDGE['help'][lang]
    
    # Transport info
    transport_words = ['transport', 'bus', 'train', 'flight', 'how to reach', 'how to go', 'travel', 'பேருந்து', 'ரயில்', 'எப்படி போவது']
    if any(w in message for w in transport_words):
        # Check if asking about a specific place
        for loc in TN_LOCATIONS:
            if loc.lower() in message:
                info = CHATBOT_KNOWLEDGE['district_info'].get(loc, {})
                if info:
                    base_info = info.get(lang, info.get('en', ''))
                    transport = CHATBOT_KNOWLEDGE['transport'][lang]
                    return f"{base_info}\n\n{transport}"
        return CHATBOT_KNOWLEDGE['transport'][lang]
    
    # Nearby places queries
    nearby_words = ['nearby', 'places', 'visit', 'see', 'tourist', 'attractions', 'what to', 'சுற்றுலா', 'இடங்கள்', 'பார்க்க']
    if any(w in message for w in nearby_words):
        for loc in TN_LOCATIONS:
            if loc.lower() in message:
                places = NEARBY_PLACES.get(loc, [])
                if places:
                    if lang == 'ta':
                        places_list = '\n'.join([f"• **{p['name_ta']}** — {p['type_ta']}" for p in places])
                        return f"📍 **{TN_TAMIL_NAMES.get(loc, loc)}** அருகிலுள்ள இடங்கள்:\n\n{places_list}"
                    else:
                        places_list = '\n'.join([f"• **{p['name']}** — {p['type']}" for p in places])
                        return f"📍 **Nearby places in {loc}:**\n\n{places_list}"
        if lang == 'ta':
            return "எந்த மாவட்டத்தின் அருகிலுள்ள இடங்கள் பற்றி அறிய விரும்புகிறீர்கள்? உதாரணம்: 'சென்னையில் சுற்றுலா இடங்கள்'"
        return "Which district's nearby places would you like to know about? For example: 'Places to visit in Chennai'"
    
    # QR code generation request
    qr_words = ['qr', 'generate', 'create', 'scan', 'உருவாக்கு']
    if any(w in message for w in qr_words):
        for loc in TN_LOCATIONS:
            if loc.lower() in message:
                if lang == 'ta':
                    return f"📱 **{TN_TAMIL_NAMES.get(loc, loc)}** க்கு QR குறியீடு உருவாக்க, தேடல் பெட்டியில் '{loc}' என்று தட்டச்சு செய்து 'QR குறியீடு உருவாக்கு' பொத்தானை அழுத்தவும்!"
                return f"📱 To generate a QR code for **{loc}**, type '{loc}' in the search box above and click 'Generate QR Code'!"
        if lang == 'ta':
            return "QR குறியீடு உருவாக்க, மேலே உள்ள தேடல் பெட்டியில் இடத்தின் பெயரை உள்ளிட்டு 'QR குறியீடு உருவாக்கு' பொத்தானை அழுத்தவும்."
        return "To generate a QR code, enter the location name in the search box above and click 'Generate QR Code'."
    
    # District-specific info
    for loc in TN_LOCATIONS:
        if loc.lower() in message:
            info = CHATBOT_KNOWLEDGE['district_info'].get(loc, {})
            if info:
                response = info.get(lang, info.get('en', ''))
                places = NEARBY_PLACES.get(loc, [])
                if places:
                    if lang == 'ta':
                        top_places = ', '.join([p['name_ta'] for p in places[:3]])
                        response += f"\n\n🏛️ முக்கிய இடங்கள்: {top_places}"
                    else:
                        top_places = ', '.join([p['name'] for p in places[:3]])
                        response += f"\n\n🏛️ Top places: {top_places}"
                return response
            else:
                tamil_name = TN_TAMIL_NAMES.get(loc, loc)
                if lang == 'ta':
                    return f"📍 **{tamil_name}** ({loc}) தமிழ்நாட்டின் ஒரு மாவட்டம். மேலும் அறிய, '{loc} சுற்றுலா இடங்கள்' என்று கேளுங்கள்."
                return f"📍 **{loc}** ({tamil_name}) is a district in Tamil Nadu. Ask 'places to visit in {loc}' for more details!"
    
    # Language switch
    if 'tamil' in message or 'தமிழ்' in message or 'switch' in message:
        if lang == 'ta':
            return "நீங்கள் ஏற்கனவே தமிழில் உள்ளீர்கள்! ஆங்கிலத்திற்கு மாற மேலே உள்ள 🌐 பொத்தானை அழுத்தவும்."
        return "To switch to Tamil, click the 🌐 language button in the header. All UI text and my responses will be in Tamil!"
    
    # Default response
    if lang == 'ta':
        return "மன்னிக்கவும், உங்கள் கேள்வியைப் புரிந்துகொள்ள முடியவில்லை. 'உதவி' என்று தட்டச்சு செய்து நான் என்ன செய்ய முடியும் என்பதைப் பாருங்கள். அல்லது ஒரு மாவட்டப் பெயரைக் குறிப்பிடுங்கள் (உதா: 'சென்னை பற்றி சொல்லுங்கள்')."
    return "I'm not sure I understood that. Type 'help' to see what I can do, or mention a district name (e.g., 'Tell me about Chennai')."


if __name__ == '__main__':
    app.run(debug=True)
