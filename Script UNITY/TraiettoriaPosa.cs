using UnityEngine;
using System;
using System.IO;
using System.Collections;
using System.Collections.Generic;
using UnityEngine.UI; // Per il Text UI

namespace PoseCapture
{
    /// <summary>
    /// Componente che raccoglie una traiettoria di pose e salva JSON in Application.persistentDataPath (visibile su Quest).
    /// Metti questo script su un GameObject nella scena e assegna i riferimenti nel Inspector.
    /// Collega il metodo StartTrajectoryCapture() all'evento OnClick del bottone (Poke Interaction -> Interactable Unity Event Wrapper).
    /// </summary>
    public class TraiettoriaPosa : MonoBehaviour
    {
        [Header("Riferimenti al Camera Rig (Meta XR)")]
        public Transform headTransform;
        public Transform leftControllerTransform;
        public Transform rightControllerTransform;
        public Transform leftEyeTransform;
        public Transform rightEyeTransform;

        [Header("File Settings")]
        public string filePrefix = "pose_trajectory_"; // mantieni pure lo stesso nome se preferisci

        [Header("Impostazioni Traiettoria")]
        [Tooltip("Durata totale della registrazione (in secondi).")]
        public float captureDurationSeconds = 5f;

        [Tooltip("Intervallo tra un campione e l'altro (in secondi).")]
        public float sampleIntervalSeconds = 0.1f;

        [Header("Debug Visivo (UI Text nel visore)")]
        [Tooltip("Trascina qui un componente Text (UI) visibile nel visore.")]
        public Text debugText;

        private bool isCapturing = false;

        private void Awake()
        {
            string path = Application.persistentDataPath;
            SetDebugMessage("[TraiettoriaPosa] Avvio. Path salvataggio:\n" + path);
        }

        /// <summary>
        /// Metodo helper per scrivere messaggi sia nei log che nel testo sul visore.
        /// </summary>
        private void SetDebugMessage(string msg)
        {
            Debug.Log(msg);
            if (debugText != null)
            {
                debugText.text = msg;
            }
        }

        /// <summary>
        /// Metodo da collegare al bottone in scena (OnClick).
        /// Avvia la registrazione della traiettoria se non è già in corso.
        /// </summary>
        public void StartTrajectoryCapture()
        {
            SetDebugMessage("[TraiettoriaPosa] Richiesta avvio registrazione traiettoria...");

            if (isCapturing)
            {
                SetDebugMessage("[TraiettoriaPosa] Registrazione già in corso, richiesta ignorata.");
                return;
            }

            if (captureDurationSeconds <= 0f || sampleIntervalSeconds <= 0f)
            {
                SetDebugMessage("[TraiettoriaPosa] ERRORE: captureDurationSeconds e sampleIntervalSeconds devono essere > 0.");
                Debug.LogError("[TraiettoriaPosa] captureDurationSeconds e sampleIntervalSeconds devono essere > 0.");
                return;
            }

            StartCoroutine(CaptureTrajectoryCoroutine());
        }

        private IEnumerator CaptureTrajectoryCoroutine()
        {
            isCapturing = true;
            SetDebugMessage("[TraiettoriaPosa] Inizio registrazione traiettoria...\nDurata: "
                            + captureDurationSeconds + " s\nIntervallo: " + sampleIntervalSeconds + " s");

            List<PoseRecord> samples = new List<PoseRecord>();
            float elapsed = 0f;

            // Registra fino a captureDurationSeconds
            while (elapsed < captureDurationSeconds)
            {
                PoseRecord record = new PoseRecord();

                // Riempi i campi con CreatePoseEntry
                record.head = CreatePoseEntry("Head", headTransform);
                record.leftController = CreatePoseEntry("LeftController", leftControllerTransform);
                record.rightController = CreatePoseEntry("RightController", rightControllerTransform);
                record.leftEye = CreatePoseEntry("LeftEye", leftEyeTransform);
                record.rightEye = CreatePoseEntry("RightEye", rightEyeTransform);

                // Metadati per il singolo campione
                record.timestampUtcIso = DateTime.UtcNow.ToString("o"); // ISO 8601
                record.applicationFrameRate = (Time.deltaTime > 0f) ? (1f / Time.deltaTime) : 0f;

                samples.Add(record);

                // Aspetta l'intervallo di campionamento
                yield return new WaitForSeconds(sampleIntervalSeconds);
                elapsed += sampleIntervalSeconds;
            }

            // Fine registrazione, salva la traiettoria
            SetDebugMessage("[TraiettoriaPosa] Registrazione completata. Salvataggio su file in corso...");
            SaveTrajectoryToFile(samples);

            isCapturing = false;
        }

        private PoseEntry CreatePoseEntry(string name, Transform t)
        {
            if (t == null)
            {
                var eNull = new PoseEntry();
                eNull.name = name;
                eNull.available = false;
                eNull.position = SimpleVector3.Zero;
                eNull.rotation = SimpleQuaternion.Identity;
                return eNull;
            }
            else
            {
                var e = new PoseEntry();
                e.name = name;
                e.available = true;
                e.position = new SimpleVector3(t.position);
                e.rotation = new SimpleQuaternion(t.rotation);
                return e;
            }
        }

        /// <summary>
        /// Salva l'intera traiettoria (lista di PoseRecord) in un singolo file JSON.
        /// </summary>
        private void SaveTrajectoryToFile(List<PoseRecord> samples)
        {
            if (samples == null || samples.Count == 0)
            {
                SetDebugMessage("[TraiettoriaPosa] Nessun campione registrato, non salvo nulla.");
                Debug.LogWarning("[TraiettoriaPosa] Nessun campione registrato, non salvo nulla.");
                return;
            }

            PoseTrajectory trajectory = new PoseTrajectory();
            trajectory.startTimestampUtcIso = samples[0].timestampUtcIso;
            trajectory.durationSeconds = captureDurationSeconds;
            trajectory.sampleIntervalSeconds = sampleIntervalSeconds;
            trajectory.samples = samples.ToArray();

            string json = JsonUtility.ToJson(trajectory, true);

            string timestamp = DateTime.UtcNow.ToString("yyyyMMdd_HHmmss");
            string filename = $"{filePrefix}{timestamp}.json";

            string folderPath = Application.persistentDataPath; // tipicamente /sdcard/Android/data/<package>/files
            if (!Directory.Exists(folderPath))
                Directory.CreateDirectory(folderPath);

            string fullPath = Path.Combine(folderPath, filename);

            try
            {
                File.WriteAllText(fullPath, json);
                string msg = "[TraiettoriaPosa] Traiettoria salvata in:\n" + fullPath;
                SetDebugMessage(msg);
                Debug.Log(msg);
            }
            catch (Exception ex)
            {
                string err = "[TraiettoriaPosa] ERRORE scrittura file:\n" + ex.Message;
                SetDebugMessage(err);
                Debug.LogError("[TraiettoriaPosa] Write error: " + ex);
            }
        }
    }

    /// <summary>
    /// Singola entry di posa.
    /// </summary>
    [Serializable]
    public class PoseEntry
    {
        public string name;
        public bool available;
        public SimpleVector3 position;
        public SimpleQuaternion rotation;

        public PoseEntry()
        {
            name = string.Empty;
            available = false;
            position = SimpleVector3.Zero;
            rotation = SimpleQuaternion.Identity;
        }

        public PoseEntry(string name, Vector3 pos, Quaternion rot)
        {
            this.name = name;
            this.available = true;
            this.position = new SimpleVector3(pos);
            this.rotation = new SimpleQuaternion(rot);
        }
    }

    /// <summary>
    /// Record che contiene tutte le pose e metadati per un singolo istante.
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

        public PoseRecord()
        {
            timestampUtcIso = DateTime.UtcNow.ToString("o");
            applicationFrameRate = 0f;
            head = new PoseEntry();
            leftController = new PoseEntry();
            rightController = new PoseEntry();
            leftEye = new PoseEntry();
            rightEye = new PoseEntry();
        }
    }

    /// <summary>
    /// Traiettoria completa: insieme di PoseRecord nel tempo.
    /// </summary>
    [Serializable]
    public class PoseTrajectory
    {
        public string startTimestampUtcIso;
        public float durationSeconds;
        public float sampleIntervalSeconds;

        // Traiettoria raggruppata con lo stesso schema dei singoli punti:
        // ogni PoseRecord contiene head, controller, occhi.
        public PoseRecord[] samples;
    }

    /// <summary>
    /// Serializzabile wrapper per Vector3
    /// </summary>
    [Serializable]
    public struct SimpleVector3
    {
        public float x;
        public float y;
        public float z;

        public SimpleVector3(float x, float y, float z)
        {
            this.x = x; this.y = y; this.z = z;
        }

        public SimpleVector3(Vector3 v)
        {
            this.x = v.x; this.y = v.y; this.z = v.z;
        }

        public Vector3 ToVector3() => new Vector3(x, y, z);

        public static SimpleVector3 Zero => new SimpleVector3(0f, 0f, 0f);
    }

    /// <summary>
    /// Serializzabile wrapper per Quaternion
    /// </summary>
    [Serializable]
    public struct SimpleQuaternion
    {
        public float x;
        public float y;
        public float z;
        public float w;

        public SimpleQuaternion(float x, float y, float z, float w)
        {
            this.x = x; this.y = y; this.z = z; this.w = w;
        }

        public SimpleQuaternion(Quaternion q)
        {
            this.x = q.x; this.y = q.y; this.z = q.z; this.w = q.w;
        }

        public Quaternion ToQuaternion() => new Quaternion(x, y, z, w);

        public static SimpleQuaternion Identity => new SimpleQuaternion(0f, 0f, 0f, 1f);
    }
}
