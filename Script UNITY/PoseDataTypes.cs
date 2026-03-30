using UnityEngine;
using System;
using System.Collections.Generic;

/// <summary>
/// Struttura semplice per rappresentare un Vector3 in formato serializzabile
/// </summary>
[Serializable]
public struct SimpleVector3
{
    public float x, y, z;

    public SimpleVector3(Vector3 vector)
    {
        x = vector.x;
        y = vector.y;
        z = vector.z;
    }

    public Vector3 ToVector3()
    {
        return new Vector3(x, y, z);
    }
}

/// <summary>
/// Struttura semplice per rappresentare un Quaternion in formato serializzabile
/// </summary>
[Serializable]
public struct SimpleQuaternion
{
    public float x, y, z, w;

    public SimpleQuaternion(Quaternion quat)
    {
        x = quat.x;
        y = quat.y;
        z = quat.z;
        w = quat.w;
    }

    public Quaternion ToQuaternion()
    {
        return new Quaternion(x, y, z, w);
    }
}

/// <summary>
/// Entry singola per una posa (oggetto, controller, testa, occhio...)
/// </summary>
[Serializable]
public class PoseEntry
{
    public string name;
    public bool available;
    public SimpleVector3 position;
    public SimpleQuaternion rotation;

    // Costruttore per pose valide
    public PoseEntry(string name, Vector3 pos, Quaternion rot)
    {
        this.name = name;
        this.available = true;
        this.position = new SimpleVector3(pos);
        this.rotation = new SimpleQuaternion(rot);
    }

    // Costruttore per pose non disponibili
    public PoseEntry(string name)
    {
        this.name = name;
        this.available = false;
        this.position = new SimpleVector3(Vector3.zero);
        this.rotation = new SimpleQuaternion(Quaternion.identity);
    }
}

/// <summary>
/// Record completo di una singola acquisizione di pose
/// </summary>
[Serializable]
public class PoseRecord
{
    public string timestampUtcIso;
    public float applicationFrameRate;

    public PoseEntry head;
    public PoseEntry leftController;
    public PoseEntry rightController;
    public PoseEntry leftEye;
    public PoseEntry rightEye;

    public List<PoseEntry> poses = new List<PoseEntry>();

    public PoseRecord()
    {
        timestampUtcIso = DateTime.UtcNow.ToString("yyyy-MM-ddTHH:mm:ssZ");
        applicationFrameRate = Application.targetFrameRate > 0 ? Application.targetFrameRate : 72f; // default Quest 3
    }
}
