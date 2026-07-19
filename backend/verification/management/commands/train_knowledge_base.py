from django.core.management.base import BaseCommand

from verification.models import TrustedDocument
from verification.services.training import KnowledgeBaseTrainer


class Command(BaseCommand):
    help = "Build a deterministic knowledge-base artifact from trusted documents."

    def add_arguments(self, parser):
        parser.add_argument("--document-type", dest="document_type", default=None)

    def handle(self, *args, **options):
        queryset = TrustedDocument.objects.filter(is_active=True)
        if options.get("document_type"):
            queryset = queryset.filter(document_type=options["document_type"])
        documents = list(queryset.order_by("created_at"))
        trainer = KnowledgeBaseTrainer()
        artifact = trainer.train_from_documents(documents, persist=True)
        self.stdout.write(self.style.SUCCESS(f"Knowledge base trained with {artifact['document_count']} documents"))
        self.stdout.write(f"Artifact: {artifact['artifact_path']}")
