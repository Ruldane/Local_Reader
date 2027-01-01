"""Problems a reader can run into, named in the language of the product."""


class ReaderError(Exception):
    """Base class. The message is shown to the reader as is."""


class NotFound(ReaderError):
    """The thing asked for does not exist."""


class InvalidRequest(ReaderError):
    """The request breaks a reading rule."""


class UnsupportedBook(ReaderError):
    """The file cannot be read: unknown format, damaged, or protected."""


class LibraryNotWritable(ReaderError):
    """The folder of the library refuses new files: wrong owner, or a full disk."""


class DriveUnavailable(ReaderError):
    """Google Drive could not bring a file."""


class EngineUnavailable(ReaderError):
    """A voice or a translation was asked for, and cannot be made now."""


class WritingFailed(ReaderError):
    """A writer could not do what it was asked. What was there before stays."""
