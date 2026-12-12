from pydantic import BaseModel, EmailStr, Field, field_validator


class User(BaseModel):
    login: EmailStr
    password: str = Field(..., min_length=8)
    
    @field_validator("login")
    @classmethod
    def check_email_domain(cls, value: str) -> str:
        domain = value.split("@")[-1].lower()
        
        if domain not in ["g.nsu.ru", "nsu.ru"]:
            raise ValueError("Регистрация разрешена только с почты НГУ")
        
        return value.lower()


class VerifyCode(BaseModel):
    temp_token: str
    verify_code: str

class Token(BaseModel):
    refresh_token: str

class Passwords(BaseModel):
    old_password: str
    new_password: str
