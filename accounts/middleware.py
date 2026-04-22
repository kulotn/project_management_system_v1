class RoleMiddleware:
    def __init__(self, get_response):
        self.get_response = get_response

    def __call__(self, request):
        if request.user.is_authenticated:
            # Get role from session, fallback to user's primary role
            active_role = request.session.get('active_role')
            if not active_role:
                active_role = request.user.role
                request.session['active_role'] = active_role
            
            request.active_role = active_role
        else:
            request.active_role = None

        response = self.get_response(request)
        return response
