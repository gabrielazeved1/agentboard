import asyncio
import contextlib
import fcntl
import os
import struct
import termios

from cidadolandia.tmux import clean_env

READ_BYTES = 64 * 1024
GRACE_SECONDS = 1


# o cliente do tmux que o servidor abre para uma sessão. aqui só se lê: não existe nenhuma função
# que escreva no terminal dele, e o cliente ainda nasce com -r (somente leitura)
class Viewer:
    def __init__(self, master, process):
        self.master = master
        self.process = process
        self.master_open = True

    # só lê de novo depois que quem consome terminar o pedaço anterior
    async def read_chunks(self):
        loop = asyncio.get_running_loop()
        ready = asyncio.Event()

        def wake_up():
            loop.remove_reader(self.master)
            ready.set()

        try:
            while self.master_open:
                loop.add_reader(self.master, wake_up)
                await ready.wait()
                ready.clear()
                try:
                    chunk = os.read(self.master, READ_BYTES)
                except BlockingIOError:
                    continue
                except OSError:
                    # sem ninguém do outro lado do terminal (o cliente saiu), o sistema responde EIO
                    return
                if not chunk:
                    return
                yield chunk
        finally:
            if self.master_open:
                loop.remove_reader(self.master)

    async def wait_until_exit(self):
        return await self.process.wait()

    # só encerra o processo que este objeto abriu: primeiro pede com calma, depois força.
    # se a tarefa for cancelada no meio (o servidor está parando), não há tempo de esperar: força já
    async def close(self):
        if self.master_open:
            self.master_open = False
            asyncio.get_running_loop().remove_reader(self.master)
            os.close(self.master)
        if self.process.returncode is not None:
            return
        try:
            await self.wait_then_force()
        except asyncio.CancelledError:
            self.force_exit()
            raise

    async def wait_then_force(self):
        try:
            await asyncio.wait_for(self.process.wait(), GRACE_SECONDS)
        except TimeoutError:
            self.process.terminate()
            try:
                await asyncio.wait_for(self.process.wait(), GRACE_SECONDS)
            except TimeoutError:
                self.force_exit()
                await self.process.wait()

    def force_exit(self):
        # o processo pode ter saído entre a última conferência e agora
        with contextlib.suppress(ProcessLookupError):
            self.process.kill()


@contextlib.asynccontextmanager
async def open_viewer(tmux_executable, session, columns, rows):
    master, slave = os.openpty()
    try:
        fcntl.ioctl(slave, termios.TIOCSWINSZ, struct.pack("HHHH", rows, columns, 0, 0))
        process = await asyncio.create_subprocess_exec(
            tmux_executable,
            "-u",
            "-T",
            "256,RGB",
            "attach-session",
            "-r",
            "-f",
            "ignore-size",
            "-t",
            f"={session}",
            stdin=slave,
            stdout=slave,
            stderr=slave,
            start_new_session=True,
            env=clean_env(),
            close_fds=True,
        )
    except BaseException:
        os.close(master)
        raise
    finally:
        os.close(slave)
    os.set_blocking(master, False)
    viewer = Viewer(master, process)
    try:
        yield viewer
    finally:
        await viewer.close()
