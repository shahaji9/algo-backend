from rest_framework import serializers

from .models import SMTPEmailConfigrations

class SMTPEmailConfigrationsSerializer(serializers.ModelSerializer):
    get_smtp_configuration = serializers.HyperlinkedIdentityField(view_name='get-smtp-configuration')
    update_smtp_configuration = serializers.HyperlinkedIdentityField(view_name='update-smtp-configuration')
    delete_smtp_configuration = serializers.HyperlinkedIdentityField(view_name='delete-smtp-configuration')

    app_label = serializers.SerializerMethodField()
    model_name = serializers.SerializerMethodField()

    class Meta:
        model = SMTPEmailConfigrations
        fields = (
            'id', 'smtp_server', 'smtp_port', 'smtp_username', 'sender_email', 'smtp_password',
            'app_label', 'model_name',
            'get_smtp_configuration', 'update_smtp_configuration', 'delete_smtp_configuration'
        )

    # return app label
    def get_app_label(self, obj):
        return obj._meta.app_label

    # return model name
    def get_model_name(self, obj):
        return obj._meta.model_name   
        