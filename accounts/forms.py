
from django import forms
from django.contrib.auth import get_user_model
from .models import Incident

User = get_user_model()


class StaffCreationForm(forms.ModelForm):

    password = forms.CharField(
        widget=forms.PasswordInput()
    )

    class Meta:
        model = User
        fields = [
            'username',
            'email',
            'first_name',
            'last_name',
            'password'
        ]

    def save(self, commit=True):
        user = super().save(commit=False)
        user.role = 'STAFF'
        user.set_password(self.cleaned_data['password'])

        if commit:
            user.save()

        return user


class StaffUpdateForm(forms.ModelForm):

    class Meta:
        model = User
        fields = [
            'username',
            'email',
            'first_name',
            'last_name'
        ]


class IncidentForm(forms.ModelForm):

    class Meta:
        model = Incident
        fields = [
            'title',
            'description',
            'severity'
        ]

        widgets = {
            'title': forms.TextInput(attrs={
                'placeholder': 'Enter incident title'
            }),
            'description': forms.Textarea(attrs={
                'placeholder': 'Describe the security incident',
                'rows': 5
            }),
            'severity': forms.Select()
        }
