from zoneinfo import available_timezones
from django import forms
from django.contrib.auth.forms import UserCreationForm
from django.contrib.auth.models import User
from .models import Reminder, Appointment, Journal, Profile
class SignupForm(UserCreationForm):
    email = forms.EmailField(required=True)
    class Meta(UserCreationForm.Meta):
        model = User
        fields = ['username', 'email', 'password1', 'password2']
class DateForm(forms.ModelForm):
    due_at = forms.DateTimeField(label='Date and time', input_formats=['%Y-%m-%dT%H:%M'], widget=forms.DateTimeInput(format='%Y-%m-%dT%H:%M', attrs={'type':'datetime-local'}))
class ReminderForm(DateForm):
    class Meta:
        model = Reminder
        fields = ['title','due_at']
class AppointmentForm(DateForm):
    class Meta:
        model = Appointment
        fields = ['professional','due_at','notes']
        widgets = {'notes': forms.Textarea(attrs={'rows':4})}
class JournalForm(forms.ModelForm):
    class Meta:
        model = Journal
        fields = ['title','body']
        widgets = {'body': forms.Textarea(attrs={'rows':10})}
class ProfileForm(forms.ModelForm):
    timezone = forms.ChoiceField(choices=[(t,t.replace('_',' ')) for t in sorted(available_timezones())])
    class Meta:
        model = Profile
        fields = ['timezone','theme','notifications','ai_consent','remember_chat','garden_style']
        labels = {'ai_consent':'Allow approved product questions and topic context to be sent to Google Gemini', 'remember_chat':'Save chat history and reuse recent product topics as context', 'notifications':'Enable reminder notifications while NourishMate is open'}
        help_texts = {'ai_consent':'Optional. Raw personal messages and private records are never sent. Google receives only fixed product questions. Review Google terms before enabling.', 'remember_chat':'Off by default. Turning this off deletes your saved conversation. Journals are never sent to the AI.'}
