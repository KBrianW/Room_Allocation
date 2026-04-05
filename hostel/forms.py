import re
from django import forms
from django.contrib.auth.models import User
from django.contrib.auth.forms import UserCreationForm
from .models import StudentProfile, Room, Application, FeeRecord


def validate_kenyan_phone(value):
    pattern = r'^(?:(?:\+254)[71]\d{8}|0[71]\d{8})$'
    if not re.match(pattern, value):
        raise forms.ValidationError(
            'Enter a valid Kenyan phone number. '
            'Use 07XXXXXXXX, 01XXXXXXXX, +2547XXXXXXXX, or +2541XXXXXXXX.'
        )


class StudentRegistrationForm(UserCreationForm):
    first_name = forms.CharField(max_length=50)
    last_name = forms.CharField(max_length=50)
    email = forms.EmailField()
    registration_number = forms.CharField(max_length=20, help_text='e.g. ANU/2024/0041')
    gender = forms.ChoiceField(choices=[('', '— Select gender —'), ('Male', 'Male'), ('Female', 'Female')])
    course = forms.ChoiceField(choices=[('', '— Select course —')] + StudentProfile.COURSE_CHOICES)
    phone = forms.CharField(
        max_length=15,
        validators=[validate_kenyan_phone],
        help_text='Format: 07XXXXXXXX, 01XXXXXXXX, +2547XXXXXXXX or +2541XXXXXXXX'
    )

    class Meta:
        model = User
        fields = ['first_name', 'last_name', 'email', 'username', 'password1', 'password2']

    def save(self, commit=True):
        user = super().save(commit=False)
        user.first_name = self.cleaned_data['first_name']
        user.last_name = self.cleaned_data['last_name']
        user.email = self.cleaned_data['email']
        if commit:
            user.save()
            profile = StudentProfile.objects.create(
                user=user,
                registration_number=self.cleaned_data['registration_number'],
                gender=self.cleaned_data['gender'],
                course=self.cleaned_data['course'],
                phone=self.cleaned_data['phone'],
            )
            FeeRecord.objects.create(student=profile)
        return user


class ProfileUpdateForm(forms.ModelForm):
    first_name = forms.CharField(max_length=50)
    last_name = forms.CharField(max_length=50)
    email = forms.EmailField()
    phone = forms.CharField(
        max_length=15,
        validators=[validate_kenyan_phone],
        help_text='Format: 07XXXXXXXX, 01XXXXXXXX, +2547XXXXXXXX or +2541XXXXXXXX'
    )

    class Meta:
        model = StudentProfile
        fields = ['phone']

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        if self.instance and self.instance.user:
            self.fields['first_name'].initial = self.instance.user.first_name
            self.fields['last_name'].initial = self.instance.user.last_name
            self.fields['email'].initial = self.instance.user.email

    def save(self, commit=True):
        profile = super().save(commit=False)
        if commit:
            profile.user.first_name = self.cleaned_data['first_name']
            profile.user.last_name = self.cleaned_data['last_name']
            profile.user.email = self.cleaned_data['email']
            profile.user.save()
            profile.phone = self.cleaned_data['phone']
            profile.save()
        return profile


class PaymentSubmissionForm(forms.ModelForm):
    class Meta:
        model = FeeRecord
        fields = ['deposit_reference']
        widgets = {
            'deposit_reference': forms.TextInput(attrs={
                'placeholder': 'e.g. QHJ7K2X9LP  (M-Pesa or bank reference)',
            }),
        }
        labels = {
            'deposit_reference': 'Payment reference number',
        }

    def clean_deposit_reference(self):
        ref = self.cleaned_data.get('deposit_reference', '').strip()
        if len(ref) < 6:
            raise forms.ValidationError('Please enter a valid reference number (at least 6 characters).')
        return ref.upper()


class PaymentVerificationForm(forms.ModelForm):
    class Meta:
        model = FeeRecord
        fields = ['notes']
        widgets = {
            'notes': forms.Textarea(attrs={
                'rows': 2,
                'placeholder': 'Optional notes (e.g. reason for rejection)...'
            }),
        }
        labels = {'notes': 'Manager notes'}


class ApplicationForm(forms.ModelForm):
    class Meta:
        model = Application
        fields = ['preferred_room', 'notes']
        widgets = {
            'notes': forms.Textarea(attrs={
                'rows': 3,
                'placeholder': 'Any special requests or accessibility needs...'
            }),
        }

    def __init__(self, student_gender, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.fields['preferred_room'].queryset = Room.objects.filter(
            gender=student_gender, is_active=True,
        )
        self.fields['preferred_room'].required = False
        self.fields['preferred_room'].empty_label = 'No preference — system will assign automatically'


class RoomForm(forms.ModelForm):
    class Meta:
        model = Room
        fields = ['room_number', 'hostel', 'room_type', 'gender', 'capacity']
        widgets = {
            'room_number': forms.NumberInput(attrs={'placeholder': 'e.g. 7'}),
        }