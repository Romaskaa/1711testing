from fastapi import FastAPI, HTTPException
from pydantic import BaseModel, Field

from db import init_db, query


app = FastAPI()
init_db()


class ClubInput(BaseModel):
    name: str


class RoomInput(BaseModel):
    name: str = Field(min_length=1)
    building: str = Field(min_length=1)
    capacity: int = Field(gt=0)


@app.get("/api/clubs")
def get_clubs():
    return query("SELECT * FROM clubs ORDER BY id", many=True)


@app.get("/api/rooms")
def get_rooms():
    return query("SELECT * FROM rooms ORDER BY id", many=True)


@app.post("/api/clubs")
def add_club(club: ClubInput):
    return query("INSERT INTO clubs (name) VALUES (%s) RETURNING *", (club.name,))


@app.put("/api/clubs/{club_id}")
def update_club(club_id: int, club: ClubInput):
    result = query(
        "UPDATE clubs SET name = %s WHERE id = %s RETURNING *",
        (club.name, club_id),
    )
    if result is None:
        raise HTTPException(404, "Клуб не найден")
    return result


@app.delete("/api/clubs/{club_id}")
def delete_club(club_id: int):
    result = query("DELETE FROM clubs WHERE id = %s RETURNING *", (club_id,))
    if result is None:
        raise HTTPException(404, "Клуб не найден")
    return result


@app.get("/api/clubs/{club_id}")
def get_club(club_id: int):
    result = query("SELECT * FROM clubs WHERE id = %s", (club_id,))
    if result is None:
        raise HTTPException(404, "Клуб не найден")
    return result


@app.get("/api/rooms/{room_id}")
def get_room(room_id: int):
    result = query("SELECT * FROM rooms WHERE id = %s", (room_id,))
    if result is None:
        raise HTTPException(404, "Аудитория не найдена")
    return result


@app.post("/api/rooms")
def add_room(room: RoomInput):
    return query(
        "INSERT INTO rooms (name, building, capacity) VALUES (%s, %s, %s) RETURNING *",
        (room.name, room.building, room.capacity),
    )


@app.put("/api/rooms/{room_id}")
def update_room(room_id: int, room: RoomInput):
    result = query(
        "UPDATE rooms SET name = %s, building = %s, capacity = %s WHERE id = %s RETURNING *",
        (room.name, room.building, room.capacity, room_id),
    )
    if result is None:
        raise HTTPException(404, "Аудитория не найдена")
    return result


@app.delete("/api/rooms/{room_id}")
def delete_room(room_id: int):
    result = query("DELETE FROM rooms WHERE id = %s RETURNING *", (room_id,))
    if result is None:
        raise HTTPException(404, "Аудитория не найдена")
    return result
