from django.contrib.auth import get_user_model
from django.urls import reverse
from rest_framework import status
from rest_framework.test import APITestCase

from billing.models import Provider
from billing.models import Invoice
from billing.models import Barrel
from billing.models import InvoiceLine


User = get_user_model()


class ProviderEndpointTests(APITestCase):
    def test_provider_list_returns_name_and_tax_id(self):
        provider = Provider.objects.create(
            name="Acme Oils",
            address="Main St 1",
            tax_id="TAX-12345",
        )
        user = User.objects.create_user(
            username="provider_user",
            password="strongpass123",
            provider=provider,
        )
        self.client.force_authenticate(user=user)

        response = self.client.get(reverse("provider-list"))

        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(len(response.data), 1)
        self.assertIn("name", response.data[0])
        self.assertIn("tax_id", response.data[0])
        self.assertEqual(response.data[0]["name"], provider.name)
        self.assertEqual(response.data[0]["tax_id"], provider.tax_id)


    def test_add_barrel_to_different_provider_error(self):
        provider1 = Provider.objects.create(
            name="Acme Oils",
            address="Main St 1",
            tax_id="TAX-12345",
        )
        provider2 = Provider.objects.create(
            name="Oils Acme",
            address="Main St 1",
            tax_id="TAX-123456",
        )
        user1 = User.objects.create_user(
            username="provider_user1",
            password="strongpass123",
            provider=provider1,)
        user2 = User.objects.create_user(
            username="provider_user2",
            password="strongpass123",
            provider=provider2,)
        invoice1 = Invoice.objects.create(
            provider=provider1,
            invoice_no="001",
            issued_on="2020-02-13"
        )
        barrel2 = Barrel.objects.create(
            provider=provider2,
            number="001",
            oil_type="base",
            liters=10,
            billed=False,
        )
        
        self.client.force_authenticate(user=user1)
        payload = {
            "barrel": barrel2.pk,
            "liters": 10,
            "unit_price": "1.00",
            "description": "Test line",
        }
        response = self.client.post(reverse("invoice-add-line", kwargs={"pk": invoice1.pk}), payload, format="json")
        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)
        self.assertEqual(barrel2.billed, False)
        self.assertEqual(InvoiceLine.objects.count(), 0)
        self.assertIn("provider", str(response.data))
    def test_user_must_not_access_others_invoices_error(self):
        providerA = Provider.objects.create(
            name="Acme Oils",
            address="Main St 1",
            tax_id="TAX-12345",
        )
        providerB = Provider.objects.create(
            name="Oils Acme",
            address="Main St 1",
            tax_id="TAX-123456",
        )
        userA = User.objects.create_user(
            username="provider_user1",
            password="strongpass123",
            provider=providerA,)
        invoiceA = Invoice.objects.create(
            provider=providerA,
            invoice_no="001",
            issued_on="2020-02-13"
        )
        invoiceB = Invoice.objects.create(
            provider=providerB,
            invoice_no="002",
            issued_on="2020-02-13"
        )
        self.client.force_authenticate(user=userA)
        """payload = {
            "barrel": barrel2.pk,
            "liters": 10,
            "unit_price": "1.00",
            "description": "Test line",
        }"""
        response = self.client.get(reverse("invoice-list"))
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(len(response.data), 1)
        self.assertEqual(response.data[0]["id"], invoiceA.id)

        url = reverse("invoice-detail", kwargs={"pk": invoiceB.pk})
        response = self.client.get(url)
        self.assertEqual(response.status_code, status.HTTP_404_NOT_FOUND)

    def test_provider_is_taken_from_loggedin_user_when_creating_barrels(self):
        providerA = Provider.objects.create(
            name="Acme Oils",
            address="Main St 1",
            tax_id="TAX-12345",
        )
        userA = User.objects.create_user(
            username="provider_user1",
            password="strongpass123",
            provider=providerA,)
        self.client.force_authenticate(user=userA)

        providerB = Provider.objects.create(
            name="Oils Acme",
            address="Main St 1",
            tax_id="TAX-123456",
        )
        barrel = Barrel.objects.create(
            provider=providerA,
            number="001",
            oil_type="base",
            liters=10,
            billed=False,
        )
        
        payload = {
        "number": "B-001",
        "oil_type": "base",
        "liters": 100,
        "provider": providerB.pk,
        }
        response = self.client.post(reverse("barrel-list"), payload, format="json")
        self.assertEqual(response.status_code, status.HTTP_201_CREATED)
        barrel = Barrel.objects.get(id=response.data["id"])
        self.assertEqual(barrel.provider_id, providerA.id)

    def test_superuser_sees_all_providers(self):
        providerA = Provider.objects.create(
            name="Acme Oils",
            address="Main St 1",
            tax_id="TAX-12345",
        )
        providerB = Provider.objects.create(
            name="Oils Acme",
            address="Main St 1",
            tax_id="TAX-123456",
        )
        user = User.objects.create_user(
            username="admin",
            password="admin",
            is_superuser = True)
        self.client.force_authenticate(user=user)
        response = self.client.get(reverse("provider-list"))
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        #self.assertEqual(len(response.data), 2)
        self.assertEqual(len(response.data), Provider.objects.count())
    
    def test_regular_user_sees_only_their_provider(self):
        providerA = Provider.objects.create(
            name="Acme Oils",
            address="Main St 1",
            tax_id="TAX-12345",
        )
        providerB = Provider.objects.create(
            name="Oils Acme",
            address="Main St 1",
            tax_id="TAX-123456",
        )
        userA = User.objects.create_user(
            username="provider_user1",
            password="strongpass123",
            provider=providerA,)
        self.client.force_authenticate(user=userA)
        response = self.client.get(reverse("provider-list"))
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        #self.assertEqual(len(response.data), 2)
        self.assertEqual(len(response.data),1)
    def test_superuser_sees_provider_data(self):
        providerA = Provider.objects.create(
            name="Acme Oils",
            address="Main St 1",
            tax_id="TAX-12345",
        )
        providerB = Provider.objects.create(
            name="Oils Acme",
            address="Main St 1",
            tax_id="TAX-123456",
        )
        user = User.objects.create_user(
            username="admin",
            password="admin",
            is_superuser = True)
        self.client.force_authenticate(user=user)
        response = self.client.get(reverse("provider-detail", kwargs={"pk": providerA.pk}))
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(response.data["id"], providerA.id)
        self.assertEqual(response.data["name"], providerA.name)
    
    def test_user_tries_access_provider_data_error(self):
        providerA = Provider.objects.create(
            name="Acme Oils",
            address="Main St 1",
            tax_id="TAX-12345",
        )
        providerB = Provider.objects.create(
            name="Oils Acme",
            address="Main St 1",
            tax_id="TAX-123456",
        )
        userA = User.objects.create_user(
            username="provider_user1",
            password="strongpass123",
            provider=providerA,)
        self.client.force_authenticate(user=userA)
        response = self.client.get(reverse("provider-detail", kwargs={"pk": providerB.pk}))
        self.assertEqual(response.status_code, status.HTTP_404_NOT_FOUND)
    
    def test_liters_to_bill(self):
        providerA = Provider.objects.create(
            name="Acme Oils",
            address="Main St 1",
            tax_id="TAX-12345",
        )
        userA = User.objects.create_user(
            username="provider_user1",
            password="strongpass123",
            provider=providerA,)
        self.client.force_authenticate(user=userA)

        barrel1 = Barrel.objects.create(
            provider=providerA,
            number="001",
            oil_type="base",
            liters=10,
            billed=False,
        )
        barrel1 = Barrel.objects.create(
            provider=providerA,
            number="002",
            oil_type="base",
            liters=20,
            billed=True,
        )
        response = self.client.get(reverse("provider-detail", kwargs={"pk": providerA.pk}))
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(response.data["billed_liters"], 20) # in the pdf it's 'liters_billed' ? hope that's fine
        self.assertEqual(response.data["liters_to_bill"], 10)

    def test_cannot_delete_billed_barrel(self):
        provider = Provider.objects.create(
            name="Acme Oils",
            address="Main St 1",
            tax_id="TAX-12345",
        )

        user = User.objects.create_user(
            username="provider_user",
            password="strongpass123",
            provider=provider,
        )

        self.client.force_authenticate(user=user)

        barrel = Barrel.objects.create(
            provider=provider,
            number="B1",
            oil_type="base",
            liters=100,
            billed=True,  #i
        )

        response = self.client.delete(reverse("barrel-detail", kwargs={"pk": barrel.pk}))

        #
        #self.assertIn(response.status_code, [status.HTTP_400_BAD_REQUEST, status.HTTP_403_FORBIDDEN],)
        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)

        self.assertTrue(Barrel.objects.filter(pk=barrel.pk).exists())
            
