from django import forms
from .models import Event, Volunteer


class EventForm(forms.ModelForm):
    class Meta:
        model = Event
        fields = ['title', 'description', 'location', 'date', 'start_time', 'end_time', 'organizer_name', 'organizer_contact', 'rsvp_url', 'image', 'tags']
        widgets = {
            'date': forms.DateInput(attrs={'type': 'date'}),
            'start_time': forms.TimeInput(attrs={'type': 'time'}),
            'end_time': forms.TimeInput(attrs={'type': 'time'}),
            'description': forms.Textarea(attrs={'rows': 4}),
            'tags': forms.TextInput(attrs={'placeholder': 'comma,separated,tags'}),
        }

    def clean_title(self):
        title = self.cleaned_data.get('title', '').strip()
        return title

    def clean_tags(self):
        tags = self.cleaned_data.get('tags', '') or ''
        # normalize spacing
        return ','.join([t.strip() for t in tags.split(',') if t.strip()])


class VolunteerApplicationForm(forms.ModelForm):
    class Meta:
        model = Volunteer
        fields = [
            'name',
            'email',
            'phone',
            'volunteer_type',
            'organization',
            'location',
            'description',
        ]
        widgets = {
            'description': forms.Textarea(attrs={'rows': 4}),
        }

    def clean_name(self):
        return self.cleaned_data['name'].strip()

    def clean_organization(self):
        return self.cleaned_data['organization'].strip()

    def clean_location(self):
        return self.cleaned_data['location'].strip()
