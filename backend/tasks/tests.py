from django.test import TestCase
from django.contrib.auth.models import User
from rest_framework.test import APITestCase, APIClient
from rest_framework import status
from .models import Contact, Company, Deal, Task, ActivityLog
from decimal import Decimal


class ActivityLogModelTest(TestCase):
    """Test the ActivityLog model"""
    
    def setUp(self):
        self.user = User.objects.create_user(
            username='testuser',
            password='testpass123'
        )
        
    def test_activity_log_creation(self):
        """Test creating an activity log entry"""
        activity = ActivityLog.objects.create(
            action='created',
            entity_type='contact',
            entity_id=1,
            entity_name='John Doe',
            user=self.user,
            description='Contact was created'
        )
        
        self.assertEqual(activity.action, 'created')
        self.assertEqual(activity.entity_type, 'contact')
        self.assertEqual(activity.user, self.user)
        self.assertIsNotNone(activity.timestamp)
        
    def test_activity_log_str_representation(self):
        """Test string representation of activity log"""
        activity = ActivityLog.objects.create(
            action='updated',
            entity_type='company',
            entity_id=5,
            entity_name='Acme Corp',
            user=self.user
        )
        
        self.assertIn('testuser', str(activity))
        self.assertIn('updated', str(activity))
        self.assertIn('Acme Corp', str(activity))
        
    def test_get_action_display_color(self):
        """Test action color mapping"""
        activity_created = ActivityLog.objects.create(
            action='created',
            entity_type='deal',
            entity_id=1,
            entity_name='Big Deal',
            user=self.user
        )
        
        activity_updated = ActivityLog.objects.create(
            action='updated',
            entity_type='deal',
            entity_id=1,
            entity_name='Big Deal',
            user=self.user
        )
        
        activity_deleted = ActivityLog.objects.create(
            action='deleted',
            entity_type='deal',
            entity_id=1,
            entity_name='Big Deal',
            user=self.user
        )
        
        self.assertEqual(activity_created.get_action_display_color(), 'success')
        self.assertEqual(activity_updated.get_action_display_color(), 'info')
        self.assertEqual(activity_deleted.get_action_display_color(), 'error')


class ActivityLogSignalTest(TestCase):
    """Test automatic activity logging through signals"""
    
    def setUp(self):
        self.user = User.objects.create_user(
            username='testuser',
            password='testpass123'
        )
        from .signals import set_current_user
        set_current_user(self.user)
        
    def test_contact_creation_logs_activity(self):
        """Test that creating a contact logs an activity"""
        initial_count = ActivityLog.objects.count()
        
        contact = Contact.objects.create(
            first_name='John',
            last_name='Doe',
            email='john@example.com',
            created_by=self.user
        )
        
        new_count = ActivityLog.objects.count()
        self.assertEqual(new_count, initial_count + 1)
        
        activity = ActivityLog.objects.latest('timestamp')
        self.assertEqual(activity.action, 'created')
        self.assertEqual(activity.entity_type, 'contact')
        self.assertEqual(activity.entity_id, contact.id)
        self.assertIn('John Doe', activity.entity_name)
        
    def test_company_update_logs_activity(self):
        """Test that updating a company logs an activity"""
        company = Company.objects.create(
            name='Acme Corp',
            created_by=self.user
        )
        
        initial_count = ActivityLog.objects.count()
        
        company.name = 'Acme Corporation'
        company.industry = 'Technology'
        company.save()
        
        new_count = ActivityLog.objects.count()
        self.assertEqual(new_count, initial_count + 1)
        
        activity = ActivityLog.objects.latest('timestamp')
        self.assertEqual(activity.action, 'updated')
        self.assertEqual(activity.entity_type, 'company')
        
    def test_deal_deletion_logs_activity(self):
        """Test that deleting a deal logs an activity"""
        company = Company.objects.create(
            name='Test Company',
            created_by=self.user
        )
        
        deal = Deal.objects.create(
            title='Big Deal',
            amount=Decimal('10000.00'),
            company=company,
            created_by=self.user
        )
        
        deal_id = deal.id
        deal_title = deal.title
        
        ActivityLog.objects.all().delete()
        
        deal.delete()
        
        activities = ActivityLog.objects.filter(entity_id=deal_id, action='deleted')
        self.assertEqual(activities.count(), 1)
        
        activity = activities.first()
        self.assertEqual(activity.entity_type, 'deal')
        self.assertIn(deal_title, activity.entity_name)


class ActivityLogAPITest(APITestCase):
    """Test the ActivityLog API endpoints"""
    
    def setUp(self):
        self.user = User.objects.create_user(
            username='testuser',
            password='testpass123'
        )
        self.client = APIClient()
        self.client.force_authenticate(user=self.user)
        
        from .signals import set_current_user
        set_current_user(self.user)
        
        self.company = Company.objects.create(
            name='Test Company',
            created_by=self.user
        )
        
        self.contact = Contact.objects.create(
            first_name='Jane',
            last_name='Smith',
            email='jane@example.com',
            company=self.company,
            created_by=self.user
        )
        
    def test_list_activities(self):
        """Test retrieving list of activities"""
        response = self.client.get('/api/activities/')
        
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertIsInstance(response.data, list)
        self.assertGreater(len(response.data), 0)
        
    def test_get_recent_activities(self):
        """Test retrieving recent activities"""
        response = self.client.get('/api/activities/recent/')
        
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertIsInstance(response.data, list)
        
    def test_filter_activities_by_entity_type(self):
        """Test filtering activities by entity type"""
        response = self.client.get('/api/activities/', {'entity_type': 'contact'})
        
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        for activity in response.data:
            self.assertEqual(activity['entity_type'], 'contact')
            
    def test_filter_activities_by_entity(self):
        """Test getting activities for a specific entity"""
        response = self.client.get('/api/activities/by_entity/', {
            'entity_type': 'contact',
            'entity_id': self.contact.id
        })
        
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertIsInstance(response.data, list)
        
    def test_activities_require_authentication(self):
        """Test that activities endpoint requires authentication"""
        self.client.force_authenticate(user=None)
        response = self.client.get('/api/activities/')
        
        self.assertEqual(response.status_code, status.HTTP_401_UNAUTHORIZED)