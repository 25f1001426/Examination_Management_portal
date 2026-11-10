class ServiceError(Exception):
    status_code = 400
    
    def __init__(self, *args,status_code = None):
        super().__init__(*args)
        if status_code:
            self.status_code = status_code

class NotFound(ServiceError):
    status_code = 404

class PermissionDenied(ServiceError):
    status_code = 403