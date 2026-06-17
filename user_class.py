# user_class.py
from datetime import datetime

class User:
    def __init__(self, data, is_dummy=True):
        """Data user (profil)"""
        self.id = data.get("id")
        self.name = data.get("name")
        self.birthday = data.get("birthday")
        self.location = data.get("location")
        self.gender = data.get("gender")
        self.interests = data.get("interests", [])
        self.personality = data.get("personality")
        self.smoking = data.get("smoking")
        self.cleanliness = data.get("cleanliness")  # untuk dummy: 1-5
        self.noise_tolerance = data.get("noise_tolerance")  # untuk dummy: 1-3
        self.budget = data.get("budget")
        
        # PREFERENCE (hanya untuk real user)
        pref = data.get("preference", {})
        self.pref_budget_min = pref.get("budget_min", pref.get("budget_range", [0, 10])[0])
        self.pref_budget_max = pref.get("budget_max", pref.get("budget_range", [0, 10])[1])
        self.pref_cleanliness = pref.get("cleanliness", "dont care")
        self.pref_personality = pref.get("personality", "either")
        self.pref_noise = pref.get("noise_tolerance", "dont care")
        self.pref_interest_option = pref.get("interest_option", "dont mind")  # "dont mind" atau "share interest"
        self.pref_age_option = pref.get("age_option", "dont mind")  # "dont mind" atau "same age"
        
        self.is_dummy = is_dummy
    
    def get_age(self):
        if not self.birthday:
            return 22
        try:
            born = datetime.strptime(self.birthday, "%Y-%m-%d")
            today = datetime.now()
            return today.year - born.year - ((today.month, today.day) < (born.month, born.day))
        except:
            return 22
    
    def calculate_match_score(self, other_user):
        """Menghitung skor kecocokan — lebih realistis"""
        
        # GENDER FILTER: kalau beda gender, langsung 0
        if self.gender != other_user.gender:
            return 0
        
        score = 0
        
        # 1. Budget (20%) — lebih ketat
        budget_diff = abs(self.budget - other_user.budget)
        if budget_diff <= 200000:
            score += 20
        elif budget_diff <= 500000:
            score += 15
        elif budget_diff <= 1000000:
            score += 10
        else:
            score += 5
        
        # 2. Cleanliness (15%) — berdasarkan level
        cleanliness_order = {"very clean": 3, "moderate": 2, "dont care": 1}
        self_clean = cleanliness_order.get(self.cleanliness, 2)
        other_clean = cleanliness_order.get(other_user.cleanliness, 2)
        clean_diff = abs(self_clean - other_clean)
        if self.pref_cleanliness == "dont care":
            # Kalau user ga peduli, tetap kasih nilai berdasarkan kesamaan
            if clean_diff == 0:
                score += 15
            elif clean_diff == 1:
                score += 10
            else:
                score += 5
        else:
            # User punya preferensi spesifik
            if other_clean >= self_clean:
                score += 15
            elif other_clean == self_clean - 1:
                score += 10
            else:
                score += 5
        
        # 3. Personality (15%) — beda dikit ga full 0
        if self.pref_personality == "either":
            # User ga peduli → nilai berdasarkan kesamaan
            if self.personality == other_user.personality:
                score += 15
            else:
                score += 8  # masih ada nilai walau beda
        else:
            if self.pref_personality == other_user.personality:
                score += 15
            else:
                score += 5  # beda tapi ga 0
        
        # 4. Noise Tolerance (15%)
        noise_order = {"easily disturbed": 3, "moderate": 2, "dont care": 1}
        self_noise = noise_order.get(self.noise_tolerance, 2)
        other_noise = noise_order.get(other_user.noise_tolerance, 2)
        noise_diff = abs(self_noise - other_noise)
        
        if self.pref_noise == "dont care":
            if noise_diff == 0:
                score += 15
            elif noise_diff == 1:
                score += 10
            else:
                score += 5
        else:
            if other_noise <= self_noise:
                score += 15
            elif other_noise == self_noise + 1:
                score += 10
            else:
                score += 5
        
        # 5. Smoking (10%) — strict (karena penting)
        if self.pref_smoking == "i dont mind":
            # User ga peduli → nilai berdasarkan kesamaan
            if self.smoking == other_user.smoking:
                score += 10
            else:
                score += 5
        elif self.pref_smoking == "i prefer someone who dont smoke":
            if other_user.smoking == "i don't smoke":
                score += 10
            else:
                score += 0  # strict!
        else:
            # I prefer someone who smoke
            if other_user.smoking == "i smoke":
                score += 10
            else:
                score += 0
        
        # 6. Interest/Hobby (15%)
        if self.pref_interest_option == "dont mind":
            # User ga peduli → nilai berdasarkan jumlah kesamaan
            shared = len(set(other_user.interests) & set(self.interests))
            if shared >= 3:
                score += 15
            elif shared == 2:
                score += 10
            elif shared == 1:
                score += 5
            else:
                score += 2  # minimal ada nilai
        else:
            # User prefer yang share interest
            shared = len(set(other_user.interests) & set(self.interests))
            if shared >= 3:
                score += 15
            elif shared == 2:
                score += 10
            elif shared == 1:
                score += 5
            else:
                score += 0
        
        # 7. Age (10%)
        age_diff = abs(self.get_age() - other_user.get_age())
        if self.pref_age_option == "dont mind":
            if age_diff == 0:
                score += 10
            elif age_diff <= 2:
                score += 7
            elif age_diff <= 4:
                score += 4
            else:
                score += 2
        else:
            if age_diff == 0:
                score += 10
            elif age_diff <= 2:
                score += 7
            elif age_diff <= 4:
                score += 4
            else:
                score += 1
        
        return score