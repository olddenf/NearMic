package com.nearmic

import android.media.AudioFormat
import android.media.AudioRecord
import android.media.MediaRecorder
import android.util.Log
import kotlinx.coroutines.*

private const val TAG = "NearMicAudio"

/**
 * 音频采集引擎：AudioRecord 采集 PCM 16000Hz 16bit mono
 */
class AudioCaptureEngine {

    companion object {
        const val SAMPLE_RATE = 16000
        const val CHANNEL_CONFIG = AudioFormat.CHANNEL_IN_MONO
        const val AUDIO_FORMAT = AudioFormat.ENCODING_PCM_16BIT
        // 每次读取 20ms 的音频数据 (16000 * 0.02 * 2字节 = 640字节)
        const val BUFFER_SIZE_MS = 20
        const val READ_SIZE = SAMPLE_RATE * BUFFER_SIZE_MS / 1000 * 2
    }

    private var audioRecord: AudioRecord? = null
    private var captureJob: Job? = null
    private val scope = CoroutineScope(Dispatchers.IO + SupervisorJob())

    var onAudioData: ((ByteArray) -> Unit)? = null

    /**
     * 开始采集。需要先授予 RECORD_AUDIO 权限。
     */
    fun start(): Boolean {
        if (audioRecord != null) {
            Log.w(TAG, "start() called but already recording")
            return false
        }

        val minBuf = AudioRecord.getMinBufferSize(SAMPLE_RATE, CHANNEL_CONFIG, AUDIO_FORMAT)
        val bufferSize = maxOf(minBuf, READ_SIZE * 2)
        Log.d(TAG, "start() minBuf=$minBuf bufferSize=$bufferSize readSize=$READ_SIZE")

        audioRecord = try {
            AudioRecord(
                MediaRecorder.AudioSource.MIC,
                SAMPLE_RATE,
                CHANNEL_CONFIG,
                AUDIO_FORMAT,
                bufferSize
            )
        } catch (e: Exception) {
            Log.e(TAG, "AudioRecord create failed", e)
            return false
        }

        if (audioRecord?.state != AudioRecord.STATE_INITIALIZED) {
            Log.e(TAG, "AudioRecord not initialized (state=${audioRecord?.state})")
            audioRecord?.release()
            audioRecord = null
            return false
        }

        audioRecord?.startRecording()
        if (audioRecord?.recordingState != AudioRecord.RECORDSTATE_RECORDING) {
            Log.e(TAG, "AudioRecord failed to start recording")
            audioRecord?.release()
            audioRecord = null
            return false
        }

        Log.d(TAG, "AudioRecord started successfully")

        captureJob = scope.launch {
            val buffer = ByteArray(READ_SIZE)
            var totalBytes = 0L
            while (isActive) {
                val record = audioRecord
                if (record == null || record.recordingState != AudioRecord.RECORDSTATE_RECORDING) {
                    Log.w(TAG, "Recording stopped unexpectedly")
                    break
                }

                val bytesRead = record.read(buffer, 0, READ_SIZE)
                if (bytesRead > 0) {
                    totalBytes += bytesRead
                    val data = if (bytesRead == READ_SIZE) {
                        buffer
                    } else {
                        buffer.copyOf(bytesRead)
                    }
                    onAudioData?.invoke(data)
                } else if (bytesRead < 0) {
                    Log.e(TAG, "AudioRecord read error: $bytesRead")
                }
            }
            Log.d(TAG, "Capture loop ended, totalBytes=$totalBytes")
        }

        return true
    }

    /**
     * 停止采集
     */
    fun stop() {
        captureJob?.cancel()
        captureJob = null
        try {
            audioRecord?.stop()
        } catch (_: Exception) {}
        try {
            audioRecord?.release()
        } catch (_: Exception) {}
        audioRecord = null
    }

    fun isRecording(): Boolean {
        return audioRecord?.recordingState == AudioRecord.RECORDSTATE_RECORDING
    }
}
