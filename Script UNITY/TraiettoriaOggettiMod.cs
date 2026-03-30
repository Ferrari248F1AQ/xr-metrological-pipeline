using UnityEngine;
using System;
using System.IO;
using System.Collections;
using System.Collections.Generic;
using UnityEngine.UI; // Per il Text UI

namespace PoseCapture
{
    /// <summary>
    /// Componente che raccoglie una traiettoria di pose per oggetti di scena (es. volante e leva cambio)
    /// e salva JSON in Application.persistentDataPath (visibile su Quest).
    /// Metti questo script su un GameObject nella scena e assegna i riferimenti nel Inspector.
    /// Collega il metodo StartObjectTrajectoryCapture() all'evento OnClick del bottone
    /// (Poke Interaction -> Interactable Unity Event Wrapper).
    /// </summary>
    public class TraiettoriaOggetti : MonoBehaviour
    {
        [Header("Riferimenti oggetti di scena")]
        [Tooltip("Transform del volante.")]
        public Transform steeringWheelTransform;
        [Tooltip("MeshCollider del volante (per campionare i vertici).")]
        public MeshCollider steeringWheelMeshCollider;

        [Tooltip("Transform della leva del cambio.")]
        public Transform gearLeverTransform;
        [Tooltip("MeshCollider della leva del cambio (per campionare i vertici).")]
        public MeshCollider gearLeverMeshCollider;

        [Header("File Settings")]
        public string filePrefix = "objects_trajectory_";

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
            Debug.Log("[TraiettoriaOggetti] Avvio. Path salvataggio: " + path);

            // Messaggio iniziale sul visore
            SetDebugMessage("[TraiettoriaOggetti] Avvio");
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
        public void StartObjectTrajectoryCapture()
        {
            SetDebugMessage("[TraiettoriaOggetti] Richiesta avvio registrazione traiettoria oggetti...");

            if (isCapturing)
            {
                SetDebugMessage("[TraiettoriaOggetti] Registrazione già in corso, richiesta ignorata.");
                return;
            }

            if (captureDurationSeconds <= 0f || sampleIntervalSeconds <= 0f)
            {
                SetDebugMessage("[TraiettoriaOggetti] ERRORE: captureDurationSeconds e sampleIntervalSeconds devono essere > 0.");
                Debug.LogError("[TraiettoriaOggetti] captureDurationSeconds e sampleIntervalSeconds devono essere > 0.");
                return;
            }

            StartCoroutine(CaptureTrajectoryCoroutine());
        }

        private IEnumerator CaptureTrajectoryCoroutine()
        {
            isCapturing = true;
            SetDebugMessage("[TraiettoriaOggetti] Inizio registrazione traiettoria...\nDurata: "
                            + captureDurationSeconds + " s\nIntervallo: " + sampleIntervalSeconds + " s");

            List<ObjectPoseRecord> samples = new List<ObjectPoseRecord>();
            float elapsed = 0f;

            // Registra fino a captureDurationSeconds
            while (elapsed < captureDurationSeconds)
            {
                ObjectPoseRecord record = new ObjectPoseRecord();

                // Metadati per il singolo campione
                record.timestampUtcIso = DateTime.UtcNow.ToString("o"); // ISO 8601
                record.applicationFrameRate = (Time.deltaTime > 0f) ? (1f / Time.deltaTime) : 0f;

                // Campionamento volante
                record.steeringWheel = SampleObject(
                    "SteeringWheel",
                    steeringWheelTransform,
                    steeringWheelMeshCollider
                );

                // Campionamento leva cambio
                record.gearLever = SampleObject(
                    "GearLever",
                    gearLeverTransform,
                    gearLeverMeshCollider
                );

                samples.Add(record);

                // Aspetta l'intervallo di campionamento
                yield return new WaitForSeconds(sampleIntervalSeconds);
                elapsed += sampleIntervalSeconds;
            }

            // Fine registrazione, salva la traiettoria
            SetDebugMessage("[TraiettoriaOggetti] Registrazione completata. Salvataggio su file in corso...");
            SaveTrajectoryToFile(samples);

            isCapturing = false;
        }

        /// <summary>
        /// Crea il campione per un singolo oggetto:
        /// - pos/rot dal Transform
        /// - 3 vertici estremi della mesh collider (stesso piano locale, massima distanza dall'origine locale)
        /// </summary>
        private ObjectSample SampleObject(string name, Transform t, MeshCollider meshCollider)
        {
            ObjectSample sample = new ObjectSample();
            sample.name = name;

            // Parte Transform
            if (t != null)
            {
                sample.transformAvailable = true;
                sample.position = new SimpleVector3(t.position);
                sample.rotation = new SimpleQuaternion(t.rotation);
            }
            else
            {
                sample.transformAvailable = false;
                sample.position = SimpleVector3.Zero;
                sample.rotation = SimpleQuaternion.Identity;
            }

            // Parte Mesh (3 vertici estremi sullo stesso piano)
            if (meshCollider != null && meshCollider.sharedMesh != null)
            {
                Vector3[] localVertices = meshCollider.sharedMesh.vertices;
                int len = localVertices != null ? localVertices.Length : 0;

                if (len > 0)
                {
                    sample.meshAvailable = true;

                    // 1) Trova il vertice più lontano dall'origine locale
                    int farIndex = 0;
                    float farDistSq = 0f;
                    for (int i = 0; i < len; i++)
                    {
                        float d2 = localVertices[i].sqrMagnitude;
                        if (d2 > farDistSq)
                        {
                            farDistSq = d2;
                            farIndex = i;
                        }
                    }

                    float planeY = localVertices[farIndex].y;

                    // Tolleranza in funzione della dimensione del collider
                    float tolerance = 0.001f;
                    float sizeMag = meshCollider.bounds.size.magnitude;
                    if (sizeMag > 0f)
                        tolerance *= sizeMag;

                    // 2) Seleziona i vertici che stanno sullo stesso piano (stesso y entro la tolleranza)
                    List<int> candidateIdx = new List<int>();
                    for (int i = 0; i < len; i++)
                    {
                        if (Mathf.Abs(localVertices[i].y - planeY) <= tolerance)
                        {
                            candidateIdx.Add(i);
                        }
                    }

                    // Se per qualche motivo non ne trova, usa tutti i vertici come fallback
                    if (candidateIdx.Count == 0)
                    {
                        for (int i = 0; i < len; i++)
                            candidateIdx.Add(i);
                    }

                    // 3) Ordina i candidati per distanza dall'origine locale (decrescente)
                    candidateIdx.Sort((a, b) =>
                        localVertices[b].sqrMagnitude.CompareTo(localVertices[a].sqrMagnitude));

                    int count = Mathf.Min(3, candidateIdx.Count);
                    sample.worldMeshVertices = new SimpleVector3[count];

                    Transform colliderTransform = meshCollider.transform;
                    for (int k = 0; k < count; k++)
                    {
                        int idx = candidateIdx[k];
                        Vector3 worldPos = colliderTransform.TransformPoint(localVertices[idx]);
                        sample.worldMeshVertices[k] = new SimpleVector3(worldPos);
                    }
                }
                else
                {
                    sample.meshAvailable = false;
                    sample.worldMeshVertices = new SimpleVector3[0];
                }
            }
            else
            {
                sample.meshAvailable = false;
                sample.worldMeshVertices = new SimpleVector3[0];
            }

            return sample;
        }

        /// <summary>
        /// Salva l'intera traiettoria (lista di ObjectPoseRecord) in un singolo file JSON.
        /// </summary>
        private void SaveTrajectoryToFile(List<ObjectPoseRecord> samples)
        {
            if (samples == null || samples.Count == 0)
            {
                SetDebugMessage("[TraiettoriaOggetti] Nessun campione registrato, non salvo nulla.");
                Debug.LogWarning("[TraiettoriaOggetti] Nessun campione registrato, non salvo nulla.");
                return;
            }

            ObjectTrajectory trajectory = new ObjectTrajectory();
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
                string msg = "[TraiettoriaOggetti] Traiettoria oggetti salvata in:\n" + fullPath;
                SetDebugMessage(msg);
                Debug.Log(msg);
            }
            catch (Exception ex)
            {
                string err = "[TraiettoriaOggetti] ERRORE scrittura file:\n" + ex.Message;
                SetDebugMessage(err);
                Debug.LogError("[TraiettoriaOggetti] Write error: " + ex);
            }
        }
    }

    /// <summary>
    /// Dati di un singolo oggetto (volante, leva) per un istante:
    /// - transform (pos/rot)
    /// - fino a 3 vertici della mesh collider in coordinate mondo
    /// </summary>
    [Serializable]
    public class ObjectSample
    {
        public string name;

        public bool transformAvailable;
        public SimpleVector3 position;
        public SimpleQuaternion rotation;

        public bool meshAvailable;
        public SimpleVector3[] worldMeshVertices;
    }

    /// <summary>
    /// Record che contiene tutte le info per un singolo istante
    /// (volante + leva cambio + metadati).
    /// </summary>
    [Serializable]
    public class ObjectPoseRecord
    {
        public string timestampUtcIso;
        public float applicationFrameRate;

        public ObjectSample steeringWheel;
        public ObjectSample gearLever;

        public ObjectPoseRecord()
        {
            timestampUtcIso = DateTime.UtcNow.ToString("o");
            applicationFrameRate = 0f;

            steeringWheel = new ObjectSample();
            gearLever = new ObjectSample();
        }
    }

    /// <summary>
    /// Traiettoria completa di volante + leva cambio nel tempo.
    /// </summary>
    [Serializable]
    public class ObjectTrajectory
    {
        public string startTimestampUtcIso;
        public float durationSeconds;
        public float sampleIntervalSeconds;

        public ObjectPoseRecord[] samples;
    }
}
