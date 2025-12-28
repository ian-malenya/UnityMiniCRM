# Activity Log System - Solution Documentation

## Feature Choice & Rationale

### Feature: Activity Log / Audit Trail System

**Why This Feature?**

I chose to implement an Activity Log system because it addresses a critical need in any CRM application: visibility and accountability. This feature provides:

1. **Audit Trail**: Complete tracking of who did what and when across all entities
2. **Compliance**: Meets regulatory requirements for data change tracking
3. **Debugging**: Helps identify issues by reviewing historical changes
4. **User Accountability**: Creates transparency in team operations
5. **Business Intelligence**: Provides insights into system usage patterns

**Business Value:**
- It increases trust through transparency
- It enables better troubleshooting and support
- It provides compliance documentation
- It helps teams understand workflow patterns
- It reduces disputes through clear change history

---

## Technical Approach & Design Decisions

### Architecture Overview

The solution follows a **signal-based architecture** that automatically captures all CRUD operations across the CRM without modifying existing code. This ensures:

- **Separation of concerns**: Activity logging is decoupled from business logic
- **Maintainability**: New models automatically get logging support
- **Performance**: Minimal overhead using database indexes and optimized queries
- **Scalability**: It can handle thousands of activities efficiently

### Key Design Decisions

#### 1. **Django Signals vs Manual Logging**
**Decision**: Use Django signals (`post_save`, `pre_delete`, `post_delete`)

**Rationale**:
- Automatic: There is No need to add logging code to every view
- Consistent: All the changes are captured uniformly
- Maintainable: Adding new models requires no additional logging code
- Reliable: Can't forget to log an action

**Trade-off**: Slightly more complex setup, but far more robust long-term

#### 2. **Middleware for User Tracking**
**Decision**: Create custom middleware to track the current user in thread-local storage

**Rationale**:
- The signals don't have access to the request object
- The thread-local storage safely passes user context to signals
- Clean separation: Views don't need to explicitly pass user information

#### 3. **JSON Field for Change Tracking**
**Decision**: Store field changes as JSON in a structured format

**Rationale**:
- Flexible: It can store any number of field changes
- Queryable: It can filter/search within changes if needed
- Readable: Its easy to display in the UI
- Standard: JSON is universally supported

**Format**:
```json
{
  "field_name": {
    "old": "previous value",
    "new": "new value"
  }
}
```

#### 4. **Read-Only API Endpoints**
**Decision**: Activities are read-only through the API (no create/update/delete)

**Rationale**:
- Integrity: It prevents tampering with audit logs
- Security: It reduces attack surface
- Compliance: Audit logs should be immutable

#### 5. **Database Indexing Strategy**
**Decision**: Add indexes on `timestamp`, `entity_type`+`entity_id`, and `user`+`timestamp`

**Rationale**:
- Performance: Most common query patterns are optimized
- Scalability: It can handle large volumes of activities
- Cost-effective: Balanced between query speed and storage

---

## Implementation Details

### Backend Implementation

#### 1. **Models** (`tasks/models.py`)
```python
class ActivityLog(models.Model):
    action = models.CharField(max_length=20, choices=ACTION_CHOICES)
    entity_type = models.CharField(max_length=20, choices=ENTITY_CHOICES)
    entity_id = models.IntegerField()
    entity_name = models.CharField(max_length=255)
    changes = models.JSONField(null=True, blank=True)
    user = models.ForeignKey(User, on_delete=models.SET_NULL, null=True)
    timestamp = models.DateTimeField(auto_now_add=True)
    description = models.TextField(blank=True)
```

**Key Features**:
- Tracks action type (created/updated/deleted)
- Stores entity type and ID for filtering
- Captures human-readable entity name
- Maintains change history in JSON
- Links to the user who performed the action

#### 2. **Signals** (`tasks/signals.py`)

**Signal Flow**:
1. User makes a change (create/update/delete)
2. Django triggers appropriate signal
3. Signal handler captures change details
4. ActivityLog entry is created automatically

**Key Functions**:
- `log_create_or_update`: Handles creation and updates
- `store_instance_before_delete`: Captures data before deletion
- `log_delete`: Creates deletion log
- `track_changes`: Compares old vs new instances to identify changes

#### 3. **Middleware** (`tasks/middleware.py`)
```python
class CurrentUserMiddleware:
    def __call__(self, request):
        set_current_user(request.user if request.user.is_authenticated else None)
        response = self.get_response(request)
        set_current_user(None)  # Clean up
        return response
```

**Purpose**: Injects current user into thread-local storage so signals can access it

#### 4. **API Endpoints** (`tasks/views.py`)

**Endpoints**:
- `GET /api/activities/` - List all activities (with filtering)
- `GET /api/activities/{id}/` - Get specific activity
- `GET /api/activities/recent/` - Get 20 most recent activities
- `GET /api/activities/by_entity/?entity_type=X&entity_id=Y` - Get activities for specific entity

**Query Parameters**:
- `entity_type`: Filter by contact/company/deal/task
- `entity_id`: Filter by specific record ID
- `user`: Filter by user ID
- `action`: Filter by created/updated/deleted

#### 5. **Serializers** (`tasks/serializers.py`)

**ActivityLogSerializer Features**:
- Includes user full name and username
- Calculates human-readable time (e.g., "2 hours ago")
- Provides action color for UI display
- Formats changes for easy reading

### Frontend Implementation

#### 1. **ActivityTimeline Component** (`components/ActivityTimeline.vue`)

**Features**:
- Timeline visualization using Vuetify components
- Filter by action type and entity type
- Expandable change details
- Color-coded actions (green=created, blue=updated, red=deleted)
- Responsive design

**Props**:
- `entityType`: Filter to specific entity type
- `entityId`: Filter to specific entity ID
- `limit`: Maximum number of activities to display
- `showFilters`: Toggle filter controls

#### 2. **Activities Page** (`views/Activities.vue`)

**Features**:
- Full-page activity log view
- Refresh button to reload activities
- Shows up to 50 recent activities
- Filter controls for action and entity type

#### 3. **API Integration** (`services/api.js`)

**New Methods**:
- `getActivities(params)`: Get filtered activities
- `getRecentActivities()`: Get recent activities
- `getActivitiesByEntity(type, id)`: Get activities for specific entity

---

## Challenges & Trade-offs

### Challenge 1: User Context in Signals
**Problem**: Django signals don't have access to the request object, making it hard to know which user performed an action.

**Solution**: Implemented middleware to store current user in thread-local storage.

**Trade-off**: Adds slight complexity but ensures accurate user tracking across all operations.

### Challenge 2: Tracking Changes on Updates
**Problem**: `post_save` signal doesn't have access to old field values.

**Solution**: Store old instance in thread-local cache before save, then compare in signal.

**Trade-off**: Requires caching instances, but provides detailed change tracking.

### Challenge 3: Handling Deletions
**Problem**: After deletion, instance data is gone.

**Solution**: Use `pre_delete` signal to capture data, then `post_delete` to create log.

**Trade-off**: Requires two signals, but captures complete deletion information.

### Challenge 4: Performance with Large Datasets
**Problem**: Could slow down with thousands of activities.

**Solution**: 
- Database indexes on common query fields
- Limit results to 100 most recent by default
- Use `select_related` to reduce database queries

**Trade-off**: Limits don't show all history, but ensures fast queries.

### Challenge 5: JSON Field Compatibility
**Problem**: SQLite's JSON support is limited compared to PostgreSQL.

**Solution**: Use simple JSON structure that works across databases.

**Trade-off**: Less advanced querying, but maximum compatibility.

---

## Setup & Testing Instructions

### Initial Setup

1. **Clone the repository**:
```bash
git clone <repository-url>
cd UnityMiniCRM
```

2. **Checkout the feature branch**:
```bash
git checkout feature/activity-log-system
```

3. **Backend Setup**:
```bash
cd backend
python -m venv venv
# On Windows:
venv\Scripts\activate
# On Mac/Linux:
source venv/bin/activate

pip install -r requirements.txt
python manage.py migrate
python manage.py createsuperuser
python manage.py runserver
```

4. **Frontend Setup** (in new terminal):
```bash
cd frontend
npm install
npm run dev
```

5. **Access the application**:
- Frontend: http://localhost:5173
- Backend API: http://localhost:8000/api
- Admin Panel: http://localhost:8000/admin

### Testing the Feature

#### Manual Testing

1. **Login** to the application
2. **Create a Contact**:
   - Navigate to Contacts
   - Click "Add Contact"
   - Fill in details and save
3. **View Activity Log**:
   - Navigate to Activities (new menu item)
   - See the creation logged
4. **Update the Contact**:
   - Edit the contact's phone or email
   - Save changes
   - Check Activities - see update with changes shown
5. **Delete the Contact**:
   - Delete the contact
   - Check Activities - see deletion logged
6. **Test Filtering**:
   - Use "Filter by action" dropdown
   - Use "Filter by type" dropdown
   - Verify filtering works correctly

#### Automated Testing

Run the test suite:
```bash
cd backend
python manage.py test tasks.tests
```

**Test Coverage**:
- Activity log model creation
- String representation
- Action color mapping
- Signal-based logging on create
- Signal-based logging on update
- Signal-based logging on delete
- API endpoint authentication
- API list activities
- API filter by entity type
-  API filter by specific entity
- Edge case: Activity with no user

**Expected Output**:
```
Creating test database...
...........
----------------------------------------------------------------------
Ran 11 tests in X.XXXs

OK
```

### Verification Checklist

- [ ] Backend server starts without errors
- [ ] Frontend builds and runs without errors
- [ ] All migrations apply successfully
- [ ] Can create contacts/companies/deals/tasks
- [ ] Activities appear in the activity log
- [ ] Activity log shows correct user
- [ ] Updates show field changes
- [ ] Deletions are logged
- [ ] Filters work correctly
- [ ] All tests pass

---

## Future Improvements

### Short-term Enhancements

1. **Activity Feed on Entity Detail Pages**
   - Show related activities on contact/company/deal detail pages
   - Quick view of entity's history without leaving the page

2. **Export Functionality**
   - Export activities to CSV/PDF for reporting
   - Useful for compliance and audits

3. **Advanced Filtering**
   - Date range filtering
   - Multiple filter combinations
   - Search within descriptions

4. **Activity Notifications**
   - Real-time notifications when someone updates a shared record
   - Email digests of important activities

### Long-term Enhancements

1. **Activity Restore/Undo**
   - Allow reverting recent changes
   - Implement with caution to maintain data integrity

2. **AI-Powered Insights**
   - Identify unusual patterns
   - Suggest process improvements based on activity data

3. **Integration with External Systems**
   - Webhook support to notify external systems of changes
   - API for third-party audit tools

4. **Performance Optimization**
   - Implement activity archiving for old records
   - Move to time-series database for better performance at scale

5. **Enhanced Change Visualization**
   - Visual diff for text changes
   - Side-by-side comparison view
   - Change highlights in record detail views

6. **Granular Permissions**
   - Role-based access to activity logs
   - Restrict viewing of sensitive changes

---

## Database Migrations

### Migration Files Created

1. **`tasks/migrations/0003_activitylog.py`**
   - Creates ActivityLog model
   - Adds indexes for performance
   - Adds choice fields for action and entity_type

### Applying Migrations

On a fresh database:
```bash
python manage.py migrate
```

To create migrations (already done):
```bash
python manage.py makemigrations
```

### Migration Safety

- All migrations are reversible
- No data loss on migration
- Indexes added for performance
- Compatible with SQLite and PostgreSQL

---

## Code Quality & Best Practices

### Followed Conventions

1. **Django Best Practices**:
   - Used signals for cross-cutting concerns
   - Proper model field types and constraints
   - Database indexes on frequently queried fields
   - DRY principle throughout

2. **REST API Standards**:
   - RESTful endpoint naming
   - Proper HTTP methods
   - Meaningful status codes
   - Consistent response format

3. **Vue.js Best Practices**:
   - Composition API for cleaner code
   - Reusable components
   - Proper prop validation
   - Reactive state management

4. **Code Style**:
   - Meaningful variable and function names
   - Comprehensive docstrings
   - Inline comments for complex logic
   - Consistent formatting

### Error Handling

- Try-catch blocks in all API calls
- Graceful fallbacks for missing data
- User-friendly error messages
- Logging for debugging

### Security Considerations

- Authentication required for all endpoints
- User context properly validated
- SQL injection prevented by ORM
- XSS prevented by Vue.js sanitization
- Read-only activity logs prevent tampering

---

## Conclusion

The Activity Log System provides a robust, scalable solution for tracking all changes in the CRM. It demonstrates:

- **Full-stack proficiency**: Django backend + Vue.js frontend
- **System design thinking**: Signals, middleware, proper architecture
- **Production readiness**: Tests, error handling, performance optimization
- **Product sense**: Solves real business problems with thoughtful UX

The feature adds significant value to the CRM by providing transparency, accountability, and valuable insights into system usage.

---

## Contact

For questions or clarifications about this implementation:
- Review the code comments
- Check the test cases for usage examples
- Contact me: ianmalenya95@gmail.com/melisa@melisa.co.ke

Thank you for reviewing this solution. 