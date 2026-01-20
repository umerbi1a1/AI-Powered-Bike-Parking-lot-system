from django import forms
from django.utils import timezone
from datetime import timedelta
from .models import Booking, ParkingSlot
import datetime
from django.contrib.auth.forms import UserCreationForm, AuthenticationForm
from django.contrib.auth.forms import UserChangeForm
from django.contrib.auth import get_user_model
User = get_user_model()



class SignUpForm(forms.ModelForm):
    password = forms.CharField(widget=forms.PasswordInput)
    confirm_password = forms.CharField(widget=forms.PasswordInput)

    class Meta:
        model = User
        fields = ['username', 'email', 'password']

    def clean(self):
        cleaned_data = super().clean()
        password = cleaned_data.get("password")
        confirm_password = cleaned_data.get("confirm_password")
        if password != confirm_password:
            raise forms.ValidationError("Passwords do not match.")




class BookingForm(forms.ModelForm):
    class Meta:
        model = Booking
        fields = ['vehicle_number', 'start_time', 'end_time', 'guest_email', 'guest_phone']
        widgets = {
            'start_time': forms.DateTimeInput(attrs={'type': 'datetime-local'}),
            'end_time': forms.DateTimeInput(attrs={'type': 'datetime-local'}),
        }
    
    def __init__(self, *args, **kwargs):
        self.user = kwargs.pop('user', None)
        super().__init__(*args, **kwargs)
        
        if not self.user or not self.user.is_authenticated:
            self.fields['guest_email'].required = True
            self.fields['guest_phone'].required = True
    
    def clean(self):
        cleaned_data = super().clean()
        start_time = cleaned_data.get('start_time')
        end_time = cleaned_data.get('end_time')
        
        if start_time and end_time:
            if start_time < timezone.now():
                raise forms.ValidationError("Start time cannot be in the past")
            if end_time <= start_time:
                raise forms.ValidationError("End time must be after start time")
            if (end_time - start_time) > datetime.timedelta(hours=24):
                raise forms.ValidationError("Maximum booking duration is 24 hours")
        
        return cleaned_data



# class BookingForm(forms.ModelForm):
#     class Meta:
#         model = Booking
#         fields = ['slot', 'start_time', 'end_time']  # Adjust as needed
#         widgets = {
#             'start_time': forms.DateTimeInput(attrs={'type': 'datetime-local'}),
#             'end_time': forms.DateTimeInput(attrs={'type': 'datetime-local'}),
#         }

#     widgets = {
#             'start_time': forms.DateTimeInput(
#                 attrs={
#                     'type': 'datetime-local',  # this enables date + time input
#                     'class': 'form-control'
#                 }
#             )
#         }
#     def __init__(self, *args, **kwargs):
#         super().__init__(*args, **kwargs)
#         self.fields['start_time'].input_formats = ['%Y-%m-%dT%H:%M']


class AdminManualEntryForm(forms.Form):
    ACTION_CHOICES = [
        ('entered', 'Vehicle Entry'),
        ('exited', 'Vehicle Exit'),
    ]
    
    vehicle_number = forms.CharField(
        max_length=20,
        required=True,
        label="Vehicle Number",
        widget=forms.TextInput(attrs={'class': 'form-control'})
    )
    action = forms.ChoiceField(
        choices=ACTION_CHOICES,
        widget=forms.Select(attrs={'class': 'form-control'})
    )
    booking_id = forms.IntegerField(
        required=False,
        label="Booking ID (if pre-booked)",
        widget=forms.NumberInput(attrs={'class': 'form-control'})
    )

class ManualEntryForm(forms.Form):
    vehicle_number = forms.CharField(
        max_length=20,
        required=True,
        label="Vehicle Number",
        widget=forms.TextInput(attrs={'class': 'form-control'})
    )

class AdminManualEntryForm(forms.Form):
    vehicle_number = forms.CharField(max_length=20)
    action = forms.ChoiceField(choices=[('entered', 'Entered'), ('exited', 'Exited')])
    booking_id = forms.IntegerField(required=False)


class UserProfileForm(UserChangeForm):
    password = None  # Remove the password field
    
    class Meta:
        model = User
        fields = ('username', 'email', 'first_name', 'last_name')