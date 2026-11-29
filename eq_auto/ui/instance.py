from PySide6.QtCore import QObject, Signal
from PySide6.QtNetwork import QLocalServer, QLocalSocket


class InstanceGuard(QObject):
    """Nur eine laufende EQ-Auto: Ein zweiter Start meldet sich beim ersten und beendet sich."""

    activated = Signal()  # ein zweiter Start wurde versucht

    def __init__(self, name: str):
        super().__init__()
        self._server: QLocalServer | None = None
        socket = QLocalSocket()
        socket.connectToServer(name)
        if socket.waitForConnected(300):
            socket.write(b"show")
            socket.waitForBytesWritten(300)
            socket.disconnectFromServer()
            self.is_primary = False
            return
        QLocalServer.removeServer(name)  # Rest eines abgestuerzten Programms
        self._server = QLocalServer(self)
        self._server.listen(name)  # schlaegt das fehl, laeuft das Programm trotzdem
        self._server.newConnection.connect(self._on_connection)
        self.is_primary = True

    def _on_connection(self) -> None:
        connection = self._server.nextPendingConnection()
        if connection:
            connection.disconnectFromServer()
        self.activated.emit()
