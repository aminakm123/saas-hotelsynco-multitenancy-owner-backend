from django.core.management.base import BaseCommand
from tenants.models import Client, Domain


class Command(BaseCommand):
    help = 'Creates a public tenant for localhost access to tenant signup endpoints'

    def handle(self, *args, **options):
        try:
            # Check if public tenant already exists
            try:
                public_tenant = Client.objects.get(schema_name='public')
                self.stdout.write(
                    self.style.WARNING('Public tenant already exists')
                )
            except Client.DoesNotExist:
                # Create public tenant
                public_tenant = Client(
                    schema_name='public',
                    name='Public Schema',
                    paid_until=None,
                    on_trial=False
                )
                public_tenant.save()
                self.stdout.write(
                    self.style.SUCCESS('Created public tenant')
                )

            # Add localhost domains if they don't exist
            domains_to_add = ['localhost', '127.0.0.1', 'localhost:8000', '127.0.0.1:8000']
            
            for domain_name in domains_to_add:
                try:
                    domain = Domain.objects.get(domain=domain_name)
                    self.stdout.write(
                        self.style.WARNING(f'Domain {domain_name} already exists')
                    )
                except Domain.DoesNotExist:
                    domain = Domain(
                        domain=domain_name,
                        tenant=public_tenant,
                        is_primary=(domain_name == 'localhost')
                    )
                    domain.save()
                    self.stdout.write(
                        self.style.SUCCESS(f'Created domain: {domain_name}')
                    )

            self.stdout.write(
                self.style.SUCCESS('Public tenant setup completed successfully!')
            )
            self.stdout.write(
                'You can now access tenant signup at: http://localhost:8000/api/tenants/signup/'
            )

        except Exception as e:
            self.stdout.write(
                self.style.ERROR(f'Error setting up public tenant: {str(e)}')
            ) 