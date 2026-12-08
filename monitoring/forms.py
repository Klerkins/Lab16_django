from django import forms
from django.utils import timezone
from .models import Device, Measurement


class MeasurementForm(forms.ModelForm):
    class Meta:
        model = Measurement
        fields = ["device", "temperature", "measured_at"]

    def __init__(self, *args, user, **kwargs):
        super().__init__(*args, **kwargs)
        self.fields["device"].queryset = (
            Device.objects.filter(owner=user).order_by("serial")
        )

    def clean_measured_at(self):
        value = self.cleaned_data["measured_at"]
        if value > timezone.now():
            raise forms.ValidationError("Час вимірювання не може бути в майбутньому.")
        return value