class CourseTrackerError(Exception):
    pass

class ValidationError(CourseTrackerError):
    pass

class DuplicateError(CourseTrackerError):
    pass

class NotFoundError(CourseTrackerError):
    pass

class StorageError(CourseTrackerError):
    pass