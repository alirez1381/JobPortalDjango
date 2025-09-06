from django_elasticsearch_dsl import Document, Index, fields
from django_elasticsearch_dsl.registries import registry
from .models import Job

job_index = Index('jobs')
job_index.settings(
    number_of_shards=1,
    number_of_replicas=0
)

@registry.register_document
class JobDocument(Document):
    employer = fields.ObjectField(
        properties={
            "id": fields.IntegerField(),
            "username": fields.TextField(),
            "email": fields.TextField(),
        }
    )

    title = fields.TextField()
    description = fields.TextField()
    requirements = fields.TextField()

    company = fields.TextField(
        fields={
            "raw": fields.KeywordField()
        }
    )
    contract_type = fields.TextField(
        fields={
            "raw": fields.KeywordField()
        }
    )
    location = fields.TextField(
        fields={
            "raw": fields.KeywordField()
        }
    )

    status = fields.KeywordField()
    salary = fields.TextField()
    website = fields.TextField()
    contact_email = fields.TextField()
    is_active = fields.BooleanField()
    created_at = fields.DateField()

    class Index:
        name = "jobs"

    class Django:
        model = Job
        fields = [
            "id",  # keep primary key
        ]
