from django.db.models.signals import post_save, post_delete, pre_delete
from django.dispatch import receiver
from django.contrib.auth import get_user_model
from .models import Contact, Company, Deal, Task, ActivityLog
import threading

User = get_user_model()

# Thread-local storage to track the current user making changes
_thread_locals = threading.local()


def get_current_user():
    """Get the current user from thread-local storage"""
    return getattr(_thread_locals, 'user', None)


def set_current_user(user):
    """Set the current user in thread-local storage"""
    _thread_locals.user = user


# Store original instances before deletion
_pending_deletions = {}


def get_entity_name(instance):
    """Get a readable name for any entity"""
    if isinstance(instance, Contact):
        return instance.full_name
    elif isinstance(instance, (Company, Deal, Task)):
        return str(instance)
    return f"Record #{instance.id}"


def get_entity_type(instance):
    """Get the entity type string"""
    if isinstance(instance, Contact):
        return 'contact'
    elif isinstance(instance, Company):
        return 'company'
    elif isinstance(instance, Deal):
        return 'deal'
    elif isinstance(instance, Task):
        return 'task'
    return None


def track_changes(old_instance, new_instance):
    """
    Compare old and new instances to track what changed.
    Returns a dict of field changes.
    """
    if not old_instance:
        return None
    
    changes = {}
    exclude_fields = ['id', 'created_at', 'updated_at', 'created_by']
    
    for field in new_instance._meta.fields:
        field_name = field.name
        if field_name in exclude_fields:
            continue
            
        old_value = getattr(old_instance, field_name, None)
        new_value = getattr(new_instance, field_name, None)
        
        # Convert to string for comparison
        old_str = str(old_value) if old_value is not None else None
        new_str = str(new_value) if new_value is not None else None
        
        if old_str != new_str:
            changes[field_name] = {
                'old': old_str,
                'new': new_str
            }
    
    return changes if changes else None


@receiver(post_save, sender=Contact)
@receiver(post_save, sender=Company)
@receiver(post_save, sender=Deal)
@receiver(post_save, sender=Task)
def log_create_or_update(sender, instance, created, **kwargs):
    """Log when a record is created or updated"""
    user = get_current_user()
    entity_type = get_entity_type(instance)
    entity_name = get_entity_name(instance)
    
    if created:
        # Record was created
        ActivityLog.objects.create(
            action='created',
            entity_type=entity_type,
            entity_id=instance.id,
            entity_name=entity_name,
            user=user,
            description=f"{entity_type.capitalize()} '{entity_name}' was created"
        )
    else:
        # Record was updated - try to get the old instance from cache
        cache_key = f"{entity_type}_{instance.id}"
        old_instance = getattr(_thread_locals, cache_key, None)
        
        changes = track_changes(old_instance, instance)
        
        ActivityLog.objects.create(
            action='updated',
            entity_type=entity_type,
            entity_id=instance.id,
            entity_name=entity_name,
            user=user,
            changes=changes,
            description=f"{entity_type.capitalize()} '{entity_name}' was updated"
        )


@receiver(pre_delete, sender=Contact)
@receiver(pre_delete, sender=Company)
@receiver(pre_delete, sender=Deal)
@receiver(pre_delete, sender=Task)
def store_instance_before_delete(sender, instance, **kwargs):
    """Store instance data before deletion"""
    entity_type = get_entity_type(instance)
    _pending_deletions[f"{entity_type}_{instance.id}"] = {
        'entity_type': entity_type,
        'entity_id': instance.id,
        'entity_name': get_entity_name(instance)
    }


@receiver(post_delete, sender=Contact)
@receiver(post_delete, sender=Company)
@receiver(post_delete, sender=Deal)
@receiver(post_delete, sender=Task)
def log_delete(sender, instance, **kwargs):
    """Log when a record is deleted"""
    user = get_current_user()
    entity_type = get_entity_type(instance)
    cache_key = f"{entity_type}_{instance.id}"
    
    # Get stored data from pre_delete signal
    stored_data = _pending_deletions.pop(cache_key, {})
    entity_name = stored_data.get('entity_name', get_entity_name(instance))
    
    ActivityLog.objects.create(
        action='deleted',
        entity_type=entity_type,
        entity_id=instance.id,
        entity_name=entity_name,
        user=user,
        description=f"{entity_type.capitalize()} '{entity_name}' was deleted"
    )