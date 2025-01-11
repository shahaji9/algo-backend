import uuid
import random

# generate uuid and otp class
class GenerateUUIDOTP:
    
    # generate otp
    def generate_otp(self):
        # generate random otp
        otp = random.randint(100000, 999999)
        
        if otp:
            return otp
    
    # generate uuid
    def generate_uuid(self):
        # generate random uuid
        uu_id = uuid.uuid4()
        if uu_id:
            return uu_id