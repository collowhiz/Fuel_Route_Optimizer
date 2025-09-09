from django import forms

class RouteForm(forms.Form):
    origin = forms.CharField(label="Start Location")
    destination = forms.CharField(label="End Location")
