from django import forms
from django.contrib.auth.forms import AuthenticationForm


class OwnerAuthenticationForm(AuthenticationForm):
    error_messages = {
        "invalid_login": "Usuário ou senha inválidos.",
        "inactive": "Usuário ou senha inválidos.",
    }

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.fields["username"].label = "Usuário"
        self.fields["password"].label = "Senha"
        for field in self.fields.values():
            field.widget.attrs["class"] = "form-control"
        self.fields["username"].widget.attrs["autocomplete"] = "username"
        self.fields["password"].widget.attrs["autocomplete"] = "current-password"


class PreferencesForm(forms.Form):
    theme = forms.ChoiceField(
        label="Tema", choices=[("auto", "Automático"), ("light", "Claro"), ("dark", "Escuro")]
    )
    density = forms.ChoiceField(
        label="Densidade das tabelas",
        choices=[("comfortable", "Confortável"), ("compact", "Compacta")],
    )
    cost_display = forms.ChoiceField(
        label="Exibição dos custos",
        choices=[
            ("rounded", "Arredondar (2 casas decimais)"),
            ("full", "Mostrar completo (6 casas decimais)"),
        ],
        required=False,
    )
    sidebar_collapsed = forms.BooleanField(label="Recolher menu no computador", required=False)

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        for field in self.fields.values():
            field.widget.attrs["class"] = (
                "form-check-input" if isinstance(field, forms.BooleanField) else "form-select"
            )
