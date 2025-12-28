from tasks.signals import set_current_user


class CurrentUserMiddleware:
    """
    Middleware to track the current user making requests.
    This allows signals to know which user performed an action.
    """
    def __init__(self, get_response):
        self.get_response = get_response

    def __call__(self, request):
        # Set the current user in thread-local storage
        user = request.user if request.user.is_authenticated else None
        set_current_user(user)
        
        response = self.get_response(request)
        
        # Clean up after request
        set_current_user(None)
        
        return response